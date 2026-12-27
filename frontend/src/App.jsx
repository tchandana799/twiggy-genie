
import { useState, useEffect, useRef } from "react";
import "./App.css";

// Groq AI Agent Backend URL
const API_URL = import.meta.env.DEV
  ? "http://localhost:5000"
  : "https://twiggy-genie-u42w.onrender.com";

function App({ token }) {
  const [message, setMessage] = useState("");

  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text:
        "Hello! Welcome to Twiggy Genie. 🍔\n" +
        "I can help you discover restaurants, explore menus " +
        "and order your favourite food. What would you like today?"
    }
  ]);

  const [loading, setLoading] = useState(false);
  const [cart, setCart] = useState(null);

  const [sessionId, setSessionId] = useState(
    () => crypto.randomUUID()
  );

  const messagesEndRef = useRef(null);
  const voice = useRef(false);

  // Auto scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, loading]);

  // Send message to AI Agent
  async function sendMessage(text = message) {
    if (!text.trim() || loading) return;

    const userMessage = text.trim();

    setMessages((previous) => [
      ...previous,
      {
        role: "user",
        text: userMessage
      }
    ]);

    setMessage("");
    setLoading(true);

    try {
      // IMPORTANT: Agent endpoint is /chat, NOT /api/chat
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",

        headers: {
          "Content-Type": "application/json",

          ...(token
            ? { Authorization: `Bearer ${token}` }
            : {})
        },

        body: JSON.stringify({
          message: userMessage,
          session_id: sessionId,
          token: token || ""
        })
      });

      // Safely read backend response
      const contentType =
        response.headers.get("content-type") || "";

      let data;

      if (contentType.includes("application/json")) {
        data = await response.json();
      } else {
        const errorText = await response.text();

        throw new Error(
          errorText || `HTTP Error ${response.status}`
        );
      }

      if (!response.ok) {
        throw new Error(
          data.detail ||
          data.error ||
          data.message ||
          `Server error: ${response.status}`
        );
      }

      // Extract AI response
      const reply =
        data.reply ||
        data.message ||
        "Sorry, I could not generate a response.";

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text:
            (data.tools?.length
              ? `Tools: ${data.tools.join(" → ")}\n\n`
              : "") + reply
        }
      ]);

      // Update cart
      if (data.cart) {
        setCart(data.cart);
      }

      // Voice response
      if (voice.current) {
        voice.current = false;

        window.speechSynthesis.cancel();

        const speech = new SpeechSynthesisUtterance(
          reply.replace(/[|*#-]/g, " ")
        );

        speech.lang = "en-IN";

        window.speechSynthesis.speak(speech);
      }

    } catch (error) {
      console.error("Twiggy Genie Error:", error);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text:
            "Sorry! I couldn't connect to Twiggy Genie backend.\n\n" +
            "Error: " + error.message +
            "\n\nPlease check your backend server and try again."
        }
      ]);

      voice.current = false;

    } finally {
      setLoading(false);
    }
  }

  // Voice input
  function listen() {
    const Recognition =
      window.SpeechRecognition ||
      window.webkitSpeechRecognition;

    if (!Recognition) {
      alert("Voice input works best in Google Chrome.");
      return;
    }

    const recognition = new Recognition();

    recognition.lang = "en-IN";
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onresult = (event) => {
      const transcript =
        event.results[0][0].transcript;

      voice.current = true;

      sendMessage(
        transcript.replace(/[.]$/, "")
      );
    };

    recognition.onerror = (event) => {
      voice.current = false;
      console.error("Voice recognition error:", event.error);
    };

    recognition.start();
  }

  // New chat
  function newChat() {
    setMessages([
      {
        role: "assistant",
        text:
          "Hello! Welcome back to Twiggy Genie! 🍔 " +
          "What would you like to eat today?"
      }
    ]);

    setMessage("");
    setCart(null);
    setSessionId(crypto.randomUUID());

    window.speechSynthesis?.cancel();
  }

  return (
    <div className="app">

      {/* SIDEBAR */}
      <aside className="sidebar">

        <h2>🍃 Twiggy Genie</h2>

        <p className="tagline">
          Your AI Food Companion
        </p>

        <button
          className="new-chat"
          onClick={newChat}
        >
          + New Chat
        </button>

        <div className="side-section">

          <p>YOUR MENU</p>

          <span>🍽️ Restaurants</span>
          <span>🥗 Vegetarian</span>
          <span>🛒 My Cart</span>
          <span>📦 My Orders</span>

        </div>

        {/* LIVE CART */}
        <div className="side-section">

          <p>LIVE CART</p>

          {cart?.items?.length ? (
            cart.items.map((item, index) => (
              <span key={item.dish_id || index}>
                {item.quantity} × {item.name}: ₹
                {item.line_total}
              </span>
            ))
          ) : (
            <span>Empty</span>
          )}

          {cart?.items?.length > 0 && (
            <strong>
              Total: ₹{cart.total}
            </strong>
          )}

        </div>

        {/* PROFILE */}
        <div className="profile">

          <div className="avatar">G</div>

          <div>
            <strong>
              {token ? "Logged In User" : "Guest User"}
            </strong>

            <small>Food Explorer</small>
          </div>

        </div>

      </aside>

      {/* MAIN CONTENT */}
      <main className="main">

        <header className="topbar">

          <div>
            <h3>Twiggy AI Assistant</h3>

            <small>
              Your personal food ordering assistant
            </small>
          </div>

          <span className="online">
            ● Online
          </span>

        </header>

        <section className="chat">

          {/* WELCOME */}
          <div className="welcome">

            <div className="food-icon">🍕</div>

            <h1>
              What are you craving today?
            </h1>

            <p>
              Tell me what you want.
              I'll find the perfect food for you.
            </p>

          </div>

          {/* MESSAGES */}
          <div className="messages">

            {messages.map((item, index) => (
              <div
                key={index}
                className={`message ${item.role}`}
              >
                {item.text}
              </div>
            ))}

            {loading && (
              <div className="message assistant">
                Twiggy Genie is thinking... 🍔
              </div>
            )}

            <div ref={messagesEndRef} />

          </div>

          {/* SUGGESTIONS */}
          <div className="suggestions">

            {[
              "Find vegetarian food",
              "Restaurants in Bengaluru",
              "Show my cart"
            ].map((item) => (
              <button
                key={item}
                onClick={() => sendMessage(item)}
                disabled={loading}
              >
                {item}
              </button>
            ))}

          </div>

          {/* CHAT INPUT */}
          <div className="input-area">

            <input
              value={message}
              onChange={(event) =>
                setMessage(event.target.value)
              }
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  sendMessage();
                }
              }}
              placeholder="Ask Twiggy Genie anything about food..."
              disabled={loading}
            />

            <button
              onClick={listen}
              disabled={loading}
              aria-label="Speak your order"
              title="Voice input"
            >
              🎤
            </button>

            <button
              onClick={() => sendMessage()}
              disabled={loading || !message.trim()}
              aria-label="Send message"
            >
              ➤
            </button>

          </div>

          <p className="footer-note">
            Powered by Twiggy Commerce API and MCP
          </p>

        </section>

      </main>

    </div>
  );
}

export default App;
