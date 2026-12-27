import { useState } from "react";
import App from "./App.jsx";

const API = import.meta.env.DEV ? "http://localhost:8000" : "";

export default function Login() {
  const [token, setToken] = useState(null);
  const [isNew, setIsNew] = useState(false);
  const [f, setF] = useState({ email: "", password: "", diet: "veg", allergens: "", city: "Bengaluru", budget: 500, address: "" });
  const [error, setError] = useState("");
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  if (token) return <App token={token} />;

  async function submit() {
    setError("");
    const body = isNew
      ? { ...f, budget: Number(f.budget), allergens: f.allergens.split(",").map((a) => a.trim().toLowerCase().replace(" ", "_")).filter(Boolean) }
      : { email: f.email, password: f.password };
    try {
      const res = await fetch(`${API}/api/auth/${isNew ? "signup" : "login"}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const data = await res.json();
      if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Check your details (password needs 8+ characters).");
      setToken(data.token);
    } catch (e) { setError(e.message); }
  }

  const box = { display: "flex", flexDirection: "column", gap: 10, maxWidth: 320, margin: "40px auto", padding: 16 };
  const field = { padding: 10, fontSize: 16 };
  const pick = (k, options) => <select style={field} value={f[k]} onChange={set(k)}>{options.map((o) => <option key={o}>{o}</option>)}</select>;
  return (
    <div style={box}>
      <h2>Twiggy Genie: {isNew ? "Sign up" : "Log in"}</h2>
      <input style={field} placeholder="Email" value={f.email} onChange={set("email")} />
      <input style={field} type="password" placeholder="Password" value={f.password} onChange={set("password")} />
      {isNew && <>
        {pick("diet", ["veg", "jain", "eggetarian", "nonveg"])}
        {pick("city", ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"])}
        <input style={field} placeholder="Allergens, e.g. peanut, dairy" value={f.allergens} onChange={set("allergens")} />
        <input style={field} type="number" placeholder="Budget" value={f.budget} onChange={set("budget")} />
        <input style={field} placeholder="Address" value={f.address} onChange={set("address")} />
      </>}
      {error && <p role="alert">{error}</p>}
      <button style={field} onClick={submit}>{isNew ? "Create account" : "Log in"}</button>
      <button style={field} onClick={() => setIsNew(!isNew)}>{isNew ? "I have an account" : "New here? Sign up"}</button>
    </div>
  );
}
