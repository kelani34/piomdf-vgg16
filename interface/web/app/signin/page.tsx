import { Github, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { signIn } from "@/auth";

export default async function SignInPage({ searchParams }: { searchParams: Promise<{ callbackUrl?: string; error?: string }> }) {
  const params = await searchParams;
  const callbackUrl = params.callbackUrl || "/";

  return (
    <main className="flex min-h-screen items-center justify-center p-4">
      <section className="hud-panel grid-shell w-full max-w-md overflow-hidden rounded-lg p-6">
        <div className="scanline" />
        <div className="relative z-10">
          <div className="mb-5 inline-flex rounded-md border border-cyan-300/25 bg-cyan-400/10 p-3 text-cyan-100">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <div className="font-mono text-xs uppercase text-cyan-100/55">operator authentication</div>
          <h1 className="mt-2 text-3xl font-black text-cyan-50">Sign In</h1>
          <p className="mt-3 text-sm leading-6 text-cyan-100/60">
            Sign in to keep scan history and reports tied to your account.
          </p>
          {params.error ? (
            <p className="text-safe mt-4 rounded-md border border-rose-400/40 bg-rose-500/10 p-3 text-xs text-rose-100">
              Sign-in failed: {params.error}. Refresh this page and try again.
            </p>
          ) : null}
          <form
            action={async () => {
              "use server";
              await signIn("github", { redirectTo: callbackUrl });
            }}
            className="mt-6"
          >
            <Button type="submit" className="w-full">
              <Github className="h-4 w-4" />
              Continue with GitHub
            </Button>
          </form>
        </div>
      </section>
    </main>
  );
}
