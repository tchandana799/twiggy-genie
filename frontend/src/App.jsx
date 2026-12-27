
import { useState, useEffect, useRef } from "react";
import "./App.css";

function App({ token }) {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hello! Welcome to Twiggy Genie. 🍔\nI can help you discover restaurants, explore menus and order your favourite food. What would you like today?"
    }
  ]);
  const [loading, setLoading] = useState(false);
  const [cart, setCart] = useState(null);
  const [sessionId, setSessionId] = useState(() => crypto.randomUUID());

  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function sendMessage(text = message) {
    if (!text.trim() || loading) return;

    const userMessage = text.trim();

    setMessages((previous) => [
      ...previous,
      { role: "user", text: userMessage }
    ]);

    setMessage("");
    setLoading(true);

    try {
      const response = await fetch(
        import.meta.env.DEV ? "http://localhost:5000/api/chat" : "/api/chat",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            message: userMessage,
            session_id: sessionId,
            token
          })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Server error");
      }

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: (data.tools?.length ? `Tools: ${data.tools.join(" → ")}\n\n` : "") + data.reply
        }
      ]);
      setCart(data.cart);
      if (voice.current) {
        voice.current = false;
        window.speechSynthesis.speak(new SpeechSynthesisUtterance(data.reply.replace(/[|*#-]/g, " ")));
      }

    } catch (error) {
      console.error("Chat error:", error);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: "Sorry! I couldn't connect to Twiggy Genie backend. Please check whether the server is running."
        }
      ]);

    } finally {
      setLoading(false);
    }
  }

  const voice = useRef(false);

  function listen() {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) return alert("Voice input works in Chrome.");
    const r = new Recognition();
    r.lang = "en-IN";
    r.onresult = (e) => {
      voice.current = true;
      sendMessage(e.results[0][0].transcript.replace(/[.]$/, ""));
    };
    r.start();
  }

  function newChat() {
    setMessages([
      {
        role: "assistant",
        text: "Hello! Welcome back to Twiggy Genie! 🍔 What would you like to eat today?"
      }
    ]);
    setMessage("");
    setCart(null);
    setSessionId(crypto.randomUUID());
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <h2>🍃 Twiggy Genie</h2>
        <p className="tagline">Your AI Food Companion</p>

        <button className="new-chat" onClick={newChat}>
          + New Chat
        </button>

        <div className="side-section">
          <p>YOUR MENU</p>
          <span>🍽️ Restaurants</span>
          <span>🥗 Vegetarian</span>
          <span>🛒 My Cart</span>
          <span>📦 My Orders</span>
        </div>

        <div className="side-section">
          <p>LIVE CART</p>
          {cart?.items?.length ? cart.items.map((i) => (
            <span key={i.dish_id}>{i.quantity} × {i.name}: ₹{i.line_total}</span>
          )) : <span>Empty</span>}
          {cart?.items?.length > 0 && <strong>Total: ₹{cart.total}</strong>}
        </div>

        <div className="profile">
          <div className="avatar">G</div>
          <div>
            <strong>Guest User</strong>
            <small>Food Explorer</small>
          </div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h3>Twiggy AI Assistant</h3>
            <small>Your personal food ordering assistant</small>
          </div>
          <span className="online">● Online</span>
        </header>

        <section className="chat">
          <div className="welcome">
            <div className="food-icon">🍕</div>
            <h1>What are you craving today?</h1>
            <p>
              Tell me what you want. I'll find the perfect food for you.
            </p>
          </div>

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
                Twiggy Genie is thinking...
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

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

          <div className="input-area">
            <input
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              onKeyDown={(event) =>
                event.key === "Enter" && sendMessage()
              }
              placeholder="Ask Twiggy Genie anything about food..."
              disabled={loading}
            />

            <button onClick={listen} disabled={loading} aria-label="Speak your order">
              🎤
            </button>

            <button
              onClick={() => sendMessage()}
              disabled={loading}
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
