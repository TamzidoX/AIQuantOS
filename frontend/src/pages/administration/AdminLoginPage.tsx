import { BrandLogo } from "../../components/BrandLogo";

interface AdminLoginPageProps {
  appName: string;
  authForm: { email: string; password: string };
  authBusy: boolean;
  authMessage: string | null;
  onEmailChange: (value: string) => void;
  onPasswordChange: (value: string) => void;
  onSubmit: () => void;
  onBack: () => void;
}

export function AdminLoginPage({
  appName,
  authForm,
  authBusy,
  authMessage,
  onEmailChange,
  onPasswordChange,
  onSubmit,
  onBack,
}: AdminLoginPageProps) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-950 px-4 py-8 text-slate-100">
      <div className="w-full max-w-md rounded-3xl border border-slate-700/80 bg-slate-900/90 p-8 shadow-2xl">
        <div className="mb-6 flex flex-col items-center">
          <BrandLogo appName={appName} subtitle="Admin access" centered />
          <p className="mt-3 text-center text-sm text-slate-400">Sign in with your administrator credentials to access the admin workspace.</p>
        </div>
        {authMessage && (
          <div className="mb-4 rounded-2xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-200">
            {authMessage}
          </div>
        )}
        <div className="space-y-4">
          <label className="grid gap-2 text-sm text-slate-300">
            Email
            <input
              type="email"
              value={authForm.email}
              onChange={(event) => onEmailChange(event.target.value)}
              className="rounded-2xl border border-slate-700 bg-slate-950 px-3 py-2 text-white outline-none ring-1 ring-transparent transition focus:ring-accent/70"
              placeholder="admin@example.com"
            />
          </label>
          <label className="grid gap-2 text-sm text-slate-300">
            Password
            <input
              type="password"
              value={authForm.password}
              onChange={(event) => onPasswordChange(event.target.value)}
              className="rounded-2xl border border-slate-700 bg-slate-950 px-3 py-2 text-white outline-none ring-1 ring-transparent transition focus:ring-accent/70"
              placeholder="Enter your password"
            />
          </label>
          <button
            type="button"
            disabled={authBusy}
            onClick={onSubmit}
            className="w-full rounded-2xl bg-accent px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-accent/90 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {authBusy ? "Signing in..." : "Admin sign in"}
          </button>
          <button
            type="button"
            onClick={onBack}
            className="w-full rounded-2xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-slate-300 transition hover:bg-slate-800"
          >
            Back to workspace
          </button>
        </div>
      </div>
    </div>
  );
}
