
let conversationStep = {};
let carts = {};
let orders = {};
let orderCounter = 1001;

// Food menu
const foodItems = {
  "paneer butter masala": 220,
  "veg biryani": 180,
  "masala dosa": 90,
  "veg fried rice": 150,
  "mushroom curry": 200
};

// Vegetarian restaurants
const restaurants = [
  "A2B",
  "Udupi Upahar",
  "Sattvam",
  "Little Italy"
];

// Calculate cart total
function calculateTotal(cart) {
  return cart.reduce(
    (sum, item) => sum + item.price * item.quantity,
    0
  );
}

// Display cart items
function displayCart(cart) {
  return cart.map((item, index) =>
    `${index + 1}. ${item.name} x ${item.quantity} - ₹${item.price * item.quantity}`
  ).join("\n");
}

// Main chatbot function
async function generateResponse(message, sessionId = "default") {

  const userMessage = message.toLowerCase().trim();

  // Initialize session
  if (!carts[sessionId]) {
    carts[sessionId] = [];
  }

  if (!orders[sessionId]) {
    orders[sessionId] = [];
  }

  if (!conversationStep[sessionId]) {
    conversationStep[sessionId] = "";
  }

  const cart = carts[sessionId];
  const userOrders = orders[sessionId];

  // Empty message
  if (!userMessage) {
    return "Please enter a message to continue. 😊";
  }

  // Greeting
  if (
    ["hi", "hello", "hey", "good morning", "good evening"].includes(userMessage)
  ) {
    return `😊 Hello! Welcome to Twiggy Genie!

I can help you:
1. Explore vegetarian food
2. Find restaurants
3. Explore menus
4. Add food to cart
5. Place orders
6. View order history
7. Track orders
8. Cancel orders

What would you like to explore today?`;
  }

  // Help
  if (userMessage === "help") {
    return `🤖 Twiggy Genie Help

You can try these commands:

• vegetarian food
• restaurants
• menu
• veg biryani
• add 2 veg biryani
• view cart
• remove veg biryani
• clear cart
• checkout
• order history
• track order TWG1001
• cancel order`;
  }

  // Explore vegetarian food
  if (
    userMessage.includes("vegetarian") ||
    userMessage.includes("veg food")
  ) {
    conversationStep[sessionId] = "food";

    return `🥗 Vegetarian Food Options

1. Paneer Butter Masala - ₹220
2. Veg Biryani - ₹180
3. Masala Dosa - ₹90
4. Veg Fried Rice - ₹150
5. Mushroom Curry - ₹200

You can type a food name directly to add it to your cart.

Would you like to explore vegetarian restaurants?`;
  }

  // Explore restaurants
  if (
    userMessage.includes("restaurant") ||
    userMessage.includes("hotels")
  ) {
    conversationStep[sessionId] = "restaurants";

    return `🍽️ Vegetarian Restaurants

${restaurants.map((r, i) => `${i + 1}. ${r}`).join("\n")}

Would you like to explore their menus?`;
  }

  // Yes after food recommendations
  if (
    userMessage === "yes" &&
    conversationStep[sessionId] === "food"
  ) {
    conversationStep[sessionId] = "restaurants";

    return `🍽️ Vegetarian Restaurants

${restaurants.map((r, i) => `${i + 1}. ${r}`).join("\n")}

Would you like to explore their menus?`;
  }

  // Yes after restaurant recommendations
  if (
    userMessage === "yes" &&
    conversationStep[sessionId] === "restaurants"
  ) {
    conversationStep[sessionId] = "menu";
    return getMenu();
  }

  // Show menu
  if (
    userMessage === "menu" ||
    userMessage.includes("show menu") ||
    userMessage.includes("explore menu")
  ) {
    conversationStep[sessionId] = "menu";
    return getMenu();
  }

  // Add food with quantity
  let foodCommand = userMessage.startsWith("add ")
    ? userMessage.slice(4).trim()
    : userMessage;

  const quantityMatch = foodCommand.match(/^(\d+)\s+(.+)$/);

  let quantity = 1;
  let foodName = foodCommand;

  if (quantityMatch) {
    quantity = parseInt(quantityMatch[1], 10);
    foodName = quantityMatch[2].trim();
  }

  if (foodItems[foodName]) {

    if (quantity < 1 || quantity > 50) {
      return "Please enter a quantity between 1 and 50.";
    }

    const existingItem = cart.find(
      item => item.name === foodName
    );

    if (existingItem) {
      existingItem.quantity += quantity;
    } else {
      cart.push({
        name: foodName,
        price: foodItems[foodName],
        quantity: quantity
      });
    }

    conversationStep[sessionId] = "menu";

    return `✅ ${foodName} added to your cart!

Quantity: ${quantity}
Price per item: ₹${foodItems[foodName]}
Subtotal: ₹${foodItems[foodName] * quantity}

Would you like to add another item or view your cart?`;
  }

  // Invalid add command
  if (userMessage.startsWith("add ")) {
    return "Sorry, that food item is not available in our menu. Please type 'menu' to see available items.";
  }

  // View cart
  if (
    userMessage.includes("cart") ||
    userMessage === "view cart"
  ) {

    if (cart.length === 0) {
      conversationStep[sessionId] = "";
      return "🛒 Your cart is empty. Add some delicious food!";
    }

    const total = calculateTotal(cart);

    conversationStep[sessionId] = "cart";

    return `🛒 Your Cart

${displayCart(cart)}

--------------------
Total Amount: ₹${total}

Would you like to place your order?
Type YES to checkout or NO to continue shopping.`;
  }

  // Remove food from cart
  if (userMessage.startsWith("remove ")) {

    const foodName = userMessage.replace("remove ", "").trim();

    const itemIndex = cart.findIndex(
      item => item.name === foodName
    );

    if (itemIndex === -1) {
      return "That item is not available in your cart.";
    }

    cart.splice(itemIndex, 1);

    if (cart.length === 0) {
      conversationStep[sessionId] = "";
      return `🗑️ ${foodName} removed.

Your cart is now empty.`;
    }

    return `🗑️ ${foodName} removed from your cart.

Current Total: ₹${calculateTotal(cart)}

Type 'view cart' to see your updated cart.`;
  }

  // Clear cart
  if (
    userMessage === "clear cart" ||
    userMessage === "empty cart"
  ) {
    cart.length = 0;
    conversationStep[sessionId] = "";

    return "🗑️ Your cart has been cleared successfully.";
  }

  // Checkout
  if (
    userMessage === "checkout" ||
    userMessage === "place order" ||
    (userMessage === "yes" && conversationStep[sessionId] === "cart")
  ) {

    if (cart.length === 0) {
      conversationStep[sessionId] = "";
      return "🛒 Your cart is empty. Please add food before checkout.";
    }

    const total = calculateTotal(cart);

    const orderId = `TWG${orderCounter++}`;

    const orderedItems = cart.map(item => ({
      name: item.name,
      price: item.price,
      quantity: item.quantity
    }));

    const newOrder = {
      orderId: orderId,
      items: orderedItems,
      total: total,
      status: "Placed",
      date: new Date().toLocaleString("en-IN")
    };

    userOrders.push(newOrder);

    const orderDetails = displayCart(cart);

    cart.length = 0;

    conversationStep[sessionId] = "ordered";

    return `🎉 Your order has been placed successfully!

Order ID: ${orderId}

Items:
${orderDetails}

--------------------
Total Amount: ₹${total}

Order Status: Placed

Thank you for ordering with Twiggy Genie! ❤️`;
  }

  // No after cart
  if (
    userMessage === "no" &&
    conversationStep[sessionId] === "cart"
  ) {
    conversationStep[sessionId] = "menu";

    return "😊 No problem! You can continue shopping. Type 'menu' to explore food items.";
  }

  // Order history
  if (
    userMessage === "order history" ||
    userMessage === "my orders" ||
    userMessage === "previous orders"
  ) {

    if (userOrders.length === 0) {
      return "📦 You have not placed any orders yet.";
    }

    return `📦 Your Order History

${userOrders.map(order => `
Order ID: ${order.orderId}
Items:
${order.items.map(item =>
  `• ${item.name} x ${item.quantity}`
).join("\n")}
Total: ₹${order.total}
Status: ${order.status}
Date: ${order.date}
`).join("\n--------------------\n")}`;
  }

  // Track order by Order ID
  if (userMessage.startsWith("track order")) {

    const orderId = userMessage
      .replace("track order", "")
      .trim()
      .toUpperCase();

    if (!orderId) {
      return "Please provide your Order ID. Example: track order TWG1001";
    }

    const order = userOrders.find(
      item => item.orderId === orderId
    );

    if (!order) {
      return `❌ Order ${orderId} not found. Please check your Order ID.`;
    }

    return `📦 Order Tracking

Order ID: ${order.orderId}

Items:
${order.items.map(item =>
  `• ${item.name} x ${item.quantity}`
).join("\n")}

Total Amount: ₹${order.total}

Current Status: ${order.status}

Date: ${order.date}

Thank you for choosing Twiggy Genie! ❤️`;
  }

  // Cancel latest order
  if (
    userMessage === "cancel order" ||
    userMessage === "cancel my order"
  ) {

    if (userOrders.length === 0) {
      return "You don't have any orders to cancel.";
    }

    const latestOrder = userOrders[userOrders.length - 1];

    if (latestOrder.status === "Cancelled") {
      return "This order has already been cancelled.";
    }

    if (latestOrder.status === "Delivered") {
      return "Sorry, delivered orders cannot be cancelled.";
    }

    latestOrder.status = "Cancelled";

    return `❌ Your order has been cancelled.

Order ID: ${latestOrder.orderId}

If you need anything else, Twiggy Genie is here to help!`;
  }

  // Default response
  return `😊 Welcome to Twiggy Genie!

I didn't understand that message.

You can try:
• Vegetarian food
• Restaurants
• Menu
• Add veg biryani
• View cart
• Checkout
• Order history
• Track order TWG1001
• Cancel order

Type 'help' for more options.`;
}

// Menu display function
function getMenu() {
  return `📋 Vegetarian Menu

1. Paneer Butter Masala - ₹220
2. Veg Biryani - ₹180
3. Masala Dosa - ₹90
4. Veg Fried Rice - ₹150
5. Mushroom Curry - ₹200

Type a food name or 'add 2 veg biryani' to order.`;
}

module.exports = { generateResponse };
