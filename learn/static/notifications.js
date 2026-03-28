// learn/static/learn/notifications.js
const ws = new WebSocket("ws://localhost:8000/ws/notifications/");

ws.onopen = () => console.log("WebSocket ouvert");
ws.onmessage = (event) => console.log("Message reçu:", event.data);
ws.onclose = () => console.log("WebSocket fermé");