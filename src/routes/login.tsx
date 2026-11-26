import { useState } from "react";
import { Link, createFileRoute, useNavigate } from "@tanstack/react-router";
import { Eye, EyeOff, LoaderCircle, ShieldCheck } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { AuthLayout } from "@/components/auth-layout";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/contexts/auth-context";
import { routeMeta } from "@/lib/route-meta";

export const Route = createFileRoute("/login")({
  head: () => ({ meta: routeMeta("Sign in", "Sign in to your InterviewAI demo workspace and continue practicing." ) }),
  component: LoginPage,
});

const schema = z.object({ email: z.string().email("Enter a valid email address."), password: z.string().min(8, "Use at least 8 characters.") });
type LoginValues = z.infer<typeof schema>;

function LoginPage() {
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");
  const { login } = useAuth();
  const navigate = useNavigate();
  const { register, handleSubmit, formState: { errors } } = useForm<LoginValues>({ resolver: zodResolver(schema), defaultValues: { email: "", password: "" } });
  const onSubmit = async (values: LoginValues) => {
    setSubmitting(true); setSubmitError("");
    try { await login(values.email, values.password); await navigate({ to: "/dashboard" }); }
    catch { setSubmitError("We couldn't sign you in. Please try again."); }
    finally { setSubmitting(false); }
  };
  return <AuthLayout eyebrow="Welcome back" title="Sign in to your space" description="Pick up where you left off and keep your practice moving.">
    <form className="space-y-4" onSubmit={handleSubmit(onSubmit)} noValidate>
      <div className="space-y-1.5"><div className="flex items-center justify-between"><Label htmlFor="email">Email address</Label><Link to="/forgot-password" className="text-xs font-medium text-primary hover:underline">Forgot password?</Link></div><Input id="email" type="email" autoComplete="email" placeholder="you@example.com" aria-invalid={Boolean(errors.email)} {...register("email")} />{errors.email && <p className="text-xs text-destructive">{errors.email.message}</p>}</div>
      <div className="space-y-1.5"><Label htmlFor="password">Password</Label><div className="relative"><Input id="password" type={showPassword ? "text" : "password"} autoComplete="current-password" placeholder="At least 8 characters" className="pr-11" aria-invalid={Boolean(errors.password)} {...register("password")} /><Button type="button" variant="ghost" size="icon" className="absolute right-1 top-1 size-8 text-muted-foreground" onClick={() => setShowPassword((value) => !value)} aria-label={showPassword ? "Hide password" : "Show password"}>{showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}</Button></div>{errors.password && <p className="text-xs text-destructive">{errors.password.message}</p>}</div>
      <label className="flex items-center gap-2.5 py-1 text-xs text-muted-foreground"><input type="checkbox" className="size-4 accent-primary" />Remember me on this device</label>
      {submitError && <p role="alert" className="border border-destructive/30 bg-destructive/5 px-3 py-2 text-xs text-destructive">{submitError}</p>}
      <Button type="submit" className="w-full gap-2" disabled={submitting}>{submitting ? <><LoaderCircle className="size-4 animate-spin" />Signing in…</> : "Sign in"}</Button>
      <p className="flex items-center justify-center gap-1.5 pt-1 text-[11px] text-muted-foreground"><ShieldCheck className="size-3.5 text-success" />Demonstration sign-in · Use any valid email and password</p>
      <p className="pt-3 text-center text-sm text-muted-foreground">New to InterviewAI? <Link to="/register" className="font-semibold text-primary hover:underline">Create an account</Link></p>
    </form>
  </AuthLayout>;
}