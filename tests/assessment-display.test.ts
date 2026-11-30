import { describe, expect, test } from "bun:test";

import {
  isValidScore,
  formatScoreRange,
  assessmentDisplay,
  formatSavedScore,
} from "../src/lib/assessment-display";

import type {
  AssessmentDetails,
} from "../src/types/assessment";

const complete: AssessmentDetails = {
  assessment_model: "test-model",
  provisional: true,
  total_questions: 5,
  scored_questions: 5,
  uncertain_questions: 0,
  coverage_percent: 100,
  score_min: 65,
  score_max: 85,
  status: "complete",
  answers: [],
};

describe("Assessment display policy", () => {

  test("preserves legacy zero", () => {
    expect(assessmentDisplay(0).value)
      .toBe("0/100");
  });

  test("preserves legacy numerical score", () => {
    expect(assessmentDisplay(82).value)
      .toBe("82/100");
  });

  test("null is not zero", () => {
    expect(isValidScore(null)).toBe(false);
    expect(assessmentDisplay(null).value)
      .toBe("Unavailable");
  });

  test("undefined is not zero", () => {
    expect(isValidScore(undefined)).toBe(false);
  });

  test("rejects invalid numerical scores", () => {
    for (const score of [
      -1, 101, NaN, Infinity, "80"
    ]) {
      expect(isValidScore(score)).toBe(false);
    }
  });

  test("complete V2 report displays range", () => {
    expect(assessmentDisplay(null, complete).value)
      .toBe("65–85/100");
  });

  test("V2 range takes precedence over exact score", () => {
    expect(assessmentDisplay(75, complete).value)
      .toBe("65–85/100");
  });

  test("incomplete report withholds overall range", () => {
    expect(assessmentDisplay(null, {
      ...complete,
      status: "incomplete",
      scored_questions: 4,
      uncertain_questions: 1,
      coverage_percent: 80,
    }).value).toBe("Unavailable");
  });

  test("inconsistent coverage withholds range", () => {
    expect(assessmentDisplay(null, {
      ...complete,
      scored_questions: 4,
      uncertain_questions: 1,
    }).value).toBe("Unavailable");
  });

  test("rejects reversed range", () => {
    expect(formatScoreRange(85, 65))
      .toBeNull();
  });

  test("rejects missing range endpoint", () => {
    expect(formatScoreRange(null, 85))
      .toBeNull();
  });

  test("accepts zero range", () => {
    expect(formatScoreRange(0, 0))
      .toBe("0–0/100");
  });

  test("list links to report without exact score", () => {
    expect(formatSavedScore(null))
      .toBe("See report");
  });

  test("list preserves numerical zero", () => {
    expect(formatSavedScore(0))
      .toBe("0/100");
  });

});
