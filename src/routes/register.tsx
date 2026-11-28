import { useState } from "react";
import { Link, createFileRoute, useNavigate } from "@tanstack/react-router";
import { Eye, EyeOff, LoaderCircle } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { AuthLayout } from "@/components/auth-layout";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/contexts/auth-context";
import { routeMeta } from "@/lib/route-meta";

export const Route = createFileRoute("/register")({
  head: () => ({ meta: routeMeta("Create your practice space", "Create a simulated InterviewAI account and start a personalized practice session." ) }),
  component: RegisterPage,
});

const schema = z.object({
  name: z.string().trim().min(2, "Enter your full name."),
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(8, "Use at least 8 characters.").regex(/[A-Za-z]/, "Add at least one letter.").regex(/[0-9]/, "Add at least one number."),
  confirmPassword: z.string().min(1, "Confirm your password."),
  accepted: z.boolean().refine((value) => value, "Please accept the terms to continue."),
}).refine((values) => values.password === values.confirmPassword, { message: "Passwords don't match.", path: ["confirmPassword"] });
type RegisterValues = z.infer<typeof schema>;

function RegisterPage() {
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const { register: createAccount } = useAuth();
  const navigate = useNavigate();
  const { register, handleSubmit, watch, formState: { errors } } = useForm<RegisterValues>({ resolver: zodResolver(schema), defaultValues: { name: "", email: "", password: "", confirmPassword: "", accepted: false } });
  const password = watch("password");
  const strength = [password.length >= 8, /[A-Za-z]/.test(password), /[0-9]/.test(password)].filter(Boolean).length;
  const onSubmit = async (values: RegisterValues) => {
    setSubmitting(true);
    try { await createAccount(values.name, values.email, values.password); await navigate({ to: "/dashboard" }); }
    finally { setSubmitting(false); }
  };
  return <AuthLayout eyebrow="Start practicing" title="Create your space" description="A few details, then you're ready to make your next interview feel familiar.">
    <form className="space-y-3.5" onSubmit={handleSubmit(onSubmit)} noValidate>
      <div className="space-y-1.5"><Label htmlFor="name">Full name</Label><Input id="name" autoComplete="name" placeholder="Alex Morgan" aria-invalid={Boolean(errors.name)} {...register("name")} />{errors.name && <p className="text-xs text-destructive">{errors.name.message}</p>}</div>
      <div className="space-y-1.5"><Label htmlFor="email">Email address</Label><Input id="email" type="email" autoComplete="email" placeholder="you@example.com" aria-invalid={Boolean(errors.email)} {...register("email")} />{errors.email && <p className="text-xs text-destructive">{errors.email.message}</p>}</div>
      <div className="space-y-1.5"><Label htmlFor="password">Password</Label><div className="relative"><Input id="password" type={showPassword ? "text" : "password"} autoComplete="new-password" placeholder="At least 8 characters" className="pr-11" aria-invalid={Boolean(errors.password)} {...register("password")} /><Button type="button" variant="ghost" size="icon" className="absolute right-1 top-1 size-8 text-muted-foreground" onClick={() => setShowPassword((value) => !value)} aria-label={showPassword ? "Hide password" : "Show password"}>{showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}</Button></div><div className="flex gap-1 pt-0.5" aria-label={`Password strength ${strength} of 3`}>{[0, 1, 2].map((item) => <span key={item} className={`h-1 flex-1 rounded-full ${strength > item ? "bg-success" : "bg-muted"}`} />)}</div>{errors.password && <p className="text-xs text-destructive">{errors.password.message}</p>}</div>
      <div className="space-y-1.5"><Label htmlFor="confirmPassword">Confirm password</Label><Input id="confirmPassword" type="password" autoComplete="new-password" placeholder="Enter your password again" aria-invalid={Boolean(errors.confirmPassword)} {...register("confirmPassword")} />{errors.confirmPassword && <p className="text-xs text-destructive">{errors.confirmPassword.message}</p>}</div>
      <label className="flex items-start gap-2.5 py-1 text-xs leading-5 text-muted-foreground"><input type="checkbox" className="mt-0.5 size-4 shrink-0 accent-primary" {...register("accepted")} /><span>I understand that my account and interview practice records will be stored to provide this service.</span></label>{errors.accepted && <p className="-mt-2 text-xs text-destructive">{errors.accepted.message}</p>}
      <Button type="submit" className="w-full gap-2" disabled={submitting}>{submitting ? <><LoaderCircle className="size-4 animate-spin" />Creating space…</> : "Create account"}</Button>
      <p className="pt-2 text-center text-sm text-muted-foreground">Already have a space? <Link to="/login" className="font-semibold text-primary hover:underline">Sign in</Link></p>
    </form>
  </AuthLayout>;
}