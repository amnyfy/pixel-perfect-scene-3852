import argparse
import hashlib
import json
import os
from pathlib import Path

from training.dataset_validation import (
    load_dataset,
    validate_split,
)


def file_hash(path):
    return hashlib.sha256(
        Path(path).read_bytes()
    ).hexdigest()


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--config", required=True)
    parser.add_argument("--train", required=True)
    parser.add_argument("--validation", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--revision")
    parser.add_argument(
        "--dry-run",
        action="store_true",
    )

    args = parser.parse_args()

    config = json.loads(
        Path(args.config).read_text()
    )

    train_rows = load_dataset(args.train)
    validation_rows = load_dataset(args.validation)

    validate_split(train_rows, validation_rows)

    if len(train_rows) < config["minimum_training_examples"]:
        raise ValueError("Insufficient training examples.")

    if len(validation_rows) < config["minimum_validation_examples"]:
        raise ValueError("Insufficient validation examples.")

    print("Dataset structural validation passed.")
    print("Training examples:", len(train_rows))
    print("Validation examples:", len(validation_rows))

    if args.dry_run:
        print("DRY RUN: No model weights updated.")
        return

    if os.environ.get("INTERVIEWAI_ENABLE_TRAINING") != "1":
        raise RuntimeError("Training is disabled.")

    if not args.revision:
        raise RuntimeError("Pin the base model revision.")

    if (
        len(args.revision) != 40
        or any(
            c not in "0123456789abcdef"
            for c in args.revision
        )
    ):
        raise RuntimeError("Use a full model commit hash.")

    output = Path(args.output).resolve()

    if output.exists():
        raise RuntimeError("Output directory already exists.")

    import torch

    from datasets import Dataset

    from transformers import (
        AutoModelForCausalLM,
        AutoTokenizer,
        BitsAndBytesConfig,
        TrainingArguments,
        Trainer,
        set_seed,
    )

    from peft import (
        LoraConfig,
        get_peft_model,
        prepare_model_for_kbit_training,
    )

    if not torch.cuda.is_available():
        raise RuntimeError("Compatible CUDA GPU required.")

    if torch.cuda.device_count() != 1:
        raise RuntimeError(
            "Expose exactly one GPU for this training script."
        )

    set_seed(config["seed"])

    dtype = (
        torch.bfloat16
        if torch.cuda.is_bf16_supported()
        else torch.float16
    )

    tokenizer = AutoTokenizer.from_pretrained(
        config["base_model"],
        revision=args.revision,
        trust_remote_code=False,
    )

    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    quantization = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=dtype,
    )

    model = AutoModelForCausalLM.from_pretrained(
        config["base_model"],
        revision=args.revision,
        quantization_config=quantization,
        device_map={"": 0},
        trust_remote_code=False,
    )

    model.config.use_cache = False

    model = prepare_model_for_kbit_training(model)

    model = get_peft_model(
        model,
        LoraConfig(
            r=config["lora_rank"],
            lora_alpha=config["lora_alpha"],
            lora_dropout=config["lora_dropout"],
            target_modules=config["target_modules"],
            bias="none",
            task_type="CAUSAL_LM",
        ),
    )

    model.print_trainable_parameters()

    def encode(row):

        prompt = [
            {
                "role": "system",
                "content": (
                    "Generate one professional interview "
                    "question matching the requested category "
                    "and difficulty."
                ),
            },
            {
                "role": "user",
                "content": row["instruction"],
            },
        ]

        full = prompt + [
            {
                "role": "assistant",
                "content": row["output"],
            }
        ]

        prefix = tokenizer.apply_chat_template(
            prompt,
            tokenize=True,
            add_generation_prompt=True,
        )

        tokens = tokenizer.apply_chat_template(
            full,
            tokenize=True,
            add_generation_prompt=False,
        )

        if tokens[:len(prefix)] != prefix:
            raise ValueError("Chat template boundary mismatch.")

        if len(tokens) > config["max_length"]:
            raise ValueError("Training example exceeds context.")

        labels = (
            [-100] * len(prefix)
            + tokens[len(prefix):]
        )

        if not any(label != -100 for label in labels):
            raise ValueError("Missing supervised output.")

        return {
            "input_ids": tokens,
            "attention_mask": [1] * len(tokens),
            "labels": labels,
        }

    def collate(features):

        length = max(
            len(item["input_ids"])
            for item in features
        )

        batch = {
            "input_ids": [],
            "attention_mask": [],
            "labels": [],
        }

        for item in features:

            padding = length - len(item["input_ids"])

            batch["input_ids"].append(
                item["input_ids"]
                + [tokenizer.pad_token_id] * padding
            )

            batch["attention_mask"].append(
                item["attention_mask"]
                + [0] * padding
            )

            batch["labels"].append(
                item["labels"]
                + [-100] * padding
            )

        return {
            key: torch.tensor(value, dtype=torch.long)
            for key, value in batch.items()
        }

    train_dataset = Dataset.from_list([
        encode(row) for row in train_rows
    ])

    validation_dataset = Dataset.from_list([
        encode(row) for row in validation_rows
    ])

    trainer = Trainer(
        model=model,
        train_dataset=train_dataset,
        eval_dataset=validation_dataset,
        data_collator=collate,
        args=TrainingArguments(
            output_dir=str(output),
            num_train_epochs=config["epochs"],
            learning_rate=config["learning_rate"],
            per_device_train_batch_size=config["batch_size"],
            per_device_eval_batch_size=1,
            gradient_accumulation_steps=(
                config["gradient_accumulation_steps"]
            ),
            gradient_checkpointing=True,
            logging_steps=10,
            eval_strategy="epoch",
            save_strategy="epoch",
            save_total_limit=2,
            bf16=dtype == torch.bfloat16,
            fp16=dtype == torch.float16,
            report_to="none",
            seed=config["seed"],
        ),
    )

    trainer.train()

    trainer.save_model(str(output / "adapter"))

    tokenizer.save_pretrained(
        str(output / "adapter")
    )

    manifest = {
        "base_model": config["base_model"],
        "base_revision": args.revision,
        "task": config["task"],
        "training_sha256": file_hash(args.train),
        "validation_sha256": file_hash(args.validation),
        "config_sha256": file_hash(args.config),
        "training_examples": len(train_rows),
        "validation_examples": len(validation_rows),
        "deployment_approved": False,
    }

    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2)
    )

    print("Adapter training completed.")
    print("Independent evaluation required.")
    print("Deployment approval: False")


if __name__ == "__main__":
    main()
