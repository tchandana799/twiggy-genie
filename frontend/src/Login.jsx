
import { useState } from "react";
import App from "./App.jsx";

const API =
  import.meta.env.VITE_API_URL ||
  "https://twiggy-genie-u42w.onrender.com";

export default function Login() {
  const [token, setToken] = useState(null);
  const [isNew, setIsNew] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [f, setF] = useState({
    email: "",
    password: "",
    diet: "veg",
    allergens: "",
    city: "Bengaluru",
    budget: 500,
    address: ""
  });

  const updateField = (key) => (e) => {
    setF((prev) => ({
      ...prev,
      [key]: e.target.value
    }));
  };

  if (token) {
    return <App token={token} />;
  }

  async function submit(e) {
    e.preventDefault();
    setError("");

    if (!f.email || !f.password) {
      setError("Please enter email and password.");
      return;
    }

    if (isNew && f.password.length < 8) {
      setError("Password must contain at least 8 characters.");
      return;
    }

    setLoading(true);

    const body = isNew
      ? {
          email: f.email.trim(),
          password: f.password,
          diet: f.diet,
          allergens: f.allergens
            .split(",")
            .map((a) =>
              a.trim().toLowerCase().replace(/\s+/g, "_")
            )
            .filter(Boolean),
          city: f.city,
          budget: Number(f.budget),
          address: f.address.trim() || "Default address"
        }
      : {
          email: f.email.trim(),
          password: f.password
        };

    try {
      const response = await fetch(
        `${API}/api/auth/${isNew ? "signup" : "login"}`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json"
          },
          body: JSON.stringify(body)
        }
      );

      const responseText = await response.text();

      let data;

      try {
        data = JSON.parse(responseText);
      } catch {
        throw new Error(
          "Invalid server response. Please check your backend deployment."
        );
      }

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Account request failed. Please check your details."
        );
      }

      const authToken =
        typeof data === "string"
          ? data
          : data.token || data.access_token;

      if (!authToken) {
        throw new Error(
          "Authentication token was not returned by the server."
        );
      }

      setToken(authToken);

    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  const box = {
    display: "flex",
    flexDirection: "column",
    gap: "12px",
    maxWidth: "350px",
    margin: "40px auto",
    padding: "24px",
    border: "1px solid #ddd",
    borderRadius: "12px",
    background: "#ffffff",
    color: "#222"
  };

  const field = {
    padding: "12px",
    fontSize: "15px",
    border: "1px solid #ccc",
    borderRadius: "6px",
    width: "100%",
    boxSizing: "border-box"
  };

  const button = {
    ...field,
    cursor: loading ? "not-allowed" : "pointer",
    background: "#f5a623",
    color: "#222",
    fontWeight: "bold",
    border: "none"
  };

  const select = (key, options) => (
    <select
      style={field}
      value={f[key]}
      onChange={updateField(key)}
    >
      {options.map((option) => (
        <option key={option} value={option}>
          {option}
        </option>
      ))}
    </select>
  );

  return (
    <div style={box}>
      <h2 style={{ textAlign: "center" }}>
        🍔 Twiggy Genie
      </h2>

      <h3 style={{ textAlign: "center" }}>
        {isNew ? "Create Your Account" : "Welcome Back"}
      </h3>

      <form
        onSubmit={submit}
        style={{
          display: "flex",
          flexDirection: "column",
          gap: "12px"
        }}
      >
        <input
          style={field}
          type="email"
          placeholder="Email Address"
          value={f.email}
          onChange={updateField("email")}
          required
        />

        <input
          style={field}
          type="password"
          placeholder="Password (minimum 8 characters)"
          value={f.password}
          onChange={updateField("password")}
          minLength={isNew ? 8 : undefined}
          required
        />

        {isNew && (
          <>
            <label>Food Preference</label>

            {select("diet", [
              "veg",
              "jain",
              "eggetarian",
              "nonveg"
            ])}

            <label>Select Your City</label>

            {select("city", [
              "Bengaluru",
              "Mumbai",
              "Delhi",
              "Hyderabad",
              "Chennai",
              "Pune"
            ])}

            <input
              style={field}
              placeholder="Allergens (e.g. peanut, dairy)"
              value={f.allergens}
              onChange={updateField("allergens")}
            />

            <input
              style={field}
              type="number"
              min="1"
              placeholder="Food Budget"
              value={f.budget}
              onChange={updateField("budget")}
              required
            />

            <input
              style={field}
              placeholder="Delivery Address"
              value={f.address}
              onChange={updateField("address")}
            />
          </>
        )}

        {error && (
          <p
            role="alert"
            style={{
              color: "red",
              fontSize: "14px"
            }}
          >
            {error}
          </p>
        )}

        <button
          type="submit"
          style={button}
          disabled={loading}
        >
          {loading
            ? "Please wait..."
            : isNew
            ? "Create Account"
            : "Log In"}
        </button>
      </form>

      <button
        style={{
          ...field,
          background: "#fff",
          cursor: "pointer"
        }}
        onClick={() => {
          setIsNew(!isNew);
          setError("");
        }}
      >
        {isNew
          ? "I have an account"
          : "New here? Sign up"}
      </button>
    </div>
  );
}
