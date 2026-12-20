import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import { Button, ErrorBox, Logo } from "../components/ui";
import { useAuth } from "../context/auth";

export default function Auth({ mode }: { mode: "login" | "register" }) {
  const { user, signIn } = useAuth();
  const from = (useLocation().state as { from?: string } | null)?.from ?? "/dashboard";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const register = mode === "register";
  if (user) return <Navigate to={from} replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!/^\S+@\S+\.\S+$/.test(email)) return setError("Enter a valid email address.");
    if (register && (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)))
      return setError("Password needs at least 8 characters, including a letter and a number.");
    if (register && password !== confirm) return setError("Passwords do not match.");
    setBusy(true);
    try {
      await signIn(mode, email, password);
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  };

  return (
    <main className="grid min-h-screen place-items-center px-4">
      <div className="card rise w-full max-w-sm p-7">
        <Link to="/"><Logo /></Link>
        <h1 className="mt-6 text-xl font-bold">{register ? "Create your account" : "Welcome back"}</h1>
        <form onSubmit={submit} noValidate className="mt-5 space-y-4">
          <label className="block text-sm text-slate-300">Email
            <input className="field mt-1" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
          <label className="block text-sm text-slate-300">Password
            <input className="field mt-1" type="password" autoComplete={register ? "new-password" : "current-password"} value={password} onChange={(e) => setPassword(e.target.value)} />
          </label>
          {register && (
            <label className="block text-sm text-slate-300">Confirm password
              <input className="field mt-1" type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} />
            </label>
          )}
          <ErrorBox error={error} />
          <Button type="submit" busy={busy} className="w-full">{register ? "Register" : "Log in"}</Button>
        </form>
        <p className="mt-4 text-center text-sm text-slate-400">
          {register ? "Already registered? " : "New here? "}
          <Link className="text-violet-300" to={register ? "/login" : "/register"}>{register ? "Log in" : "Create an account"}</Link>
        </p>
      </div>
    </main>
  );
}
