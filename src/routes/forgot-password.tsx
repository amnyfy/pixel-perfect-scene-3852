import { useState } from "react";
import { Link, createFileRoute } from "@tanstack/react-router";
import { CheckCircle2, Mail } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { AuthLayout } from "@/components/auth-layout";
import { routeMeta } from "@/lib/route-meta";

export const Route = createFileRoute("/forgot-password")({
  head: () => ({ meta: routeMeta("Reset password", "Request a password reset for your InterviewAI demo account.") }),
  component: ForgotPasswordPage,
});

function ForgotPasswordPage() {
  const [sent, setSent] = useState(false);
  return <AuthLayout eyebrow="Account access" title="Reset your password" description="Enter your email to continue. In this demo, no email will be sent.">
    {sent ? <div className="border border-success/30 bg-success/5 p-5"><CheckCircle2 className="size-6 text-success" /><h2 className="mt-3 text-sm font-semibold">Request noted</h2><p className="mt-1 text-sm leading-6 text-muted-foreground">Password resets aren't connected in this demo. Return to sign in to access your local practice space.</p><Button asChild className="mt-5 w-full"><Link to="/login">Back to sign in</Link></Button></div> : <form className="space-y-4" onSubmit={(event) => { event.preventDefault(); setSent(true); }}><div className="space-y-1.5"><Label htmlFor="email">Email address</Label><div className="relative"><Mail className="absolute left-3 top-2.5 size-4 text-muted-foreground" /><Input id="email" type="email" required placeholder="you@example.com" className="pl-9" /></div></div><Button type="submit" className="w-full">Continue</Button><p className="pt-2 text-center text-sm text-muted-foreground"><Link to="/login" className="font-semibold text-primary hover:underline">Back to sign in</Link></p></form>}
  </AuthLayout>;
}