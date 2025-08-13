class WebSocketService {
  constructor() {
    this.socket = null;
    this.clientId = null;
    this.listeners = new Map();
  }

  connect(clientId = null) {
    // This guard is now more robust. It prevents creating a new connection
    // if one is already open or in the process of connecting. If the socket
    // is null or closed, it proceeds to create a new one.
    if (this.socket && this.socket.readyState !== WebSocket.CLOSED) {
      return Promise.resolve();
    }

    this.clientId = clientId || this.generateClientId();
    const wsUrl = process.env.REACT_APP_WS_URL || 'ws://localhost:8000';
    
    return new Promise((resolve, reject) => {
      try {
        this.socket = new WebSocket(`${wsUrl}/ws/${this.clientId}`);
        
        this.socket.onopen = () => {
          console.log('WebSocket connected');
          resolve();
        };

        this.socket.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            this.handleMessage(data);
          } catch (error) {
            console.error('Error parsing WebSocket message:', error);
          }
        };

        this.socket.onclose = () => {
          console.log('WebSocket disconnected');
          // We no longer set this.socket to null here. The connect() method
          // is now responsible for checking the readyState and re-creating
          // the connection if it's closed. This makes the service more
          // resilient to the React Strict Mode lifecycle.
        };

        this.socket.onerror = (event) => {
          // The 'error' event for WebSockets is a generic Event object,
          // not a detailed Error object. Logging the event itself is not very useful.
          // We log a descriptive message and reject the promise with a proper Error.
          const errorMessage = 'WebSocket connection failed. Check the server status and network connection.';
          console.error(errorMessage, event);
          reject(new Error(errorMessage));
        };
      } catch (error) {
        reject(error);
      }
    });
  }

  disconnect() {
    if (this.socket) {
      this.socket.close();
      this.socket = null;
    }
    this.listeners.clear();
  }

  sendMessage(message) {
    console.log('Attempting to send message:', message);
    console.log('Socket state:', this.socket ? this.socket.readyState : 'No socket');
    if (this.socket && this.socket.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(message));
      console.log('Message sent successfully.');
    } else {
      console.error('WebSocket is not connected or not in OPEN state.');
    }
  }

  sendChatMessage(message) {
    this.sendMessage({
      type: 'chat_message',
      message: message,
      timestamp: new Date().toISOString()
    });
  }

  startResearch(query, options = {}) {
    this.sendMessage({
      type: 'start_research',
      query: query,
      options: options,
      timestamp: new Date().toISOString()
    });
  }

  addEventListener(eventType, callback) {
    // This is a robust way to handle React's Strict Mode re-renders.
    // It ensures that for any given event type, there is only one listener
    // from the component by overwriting any previous listeners. This prevents
    // duplicate message handling.
    this.listeners.set(eventType, [callback]);
  }

  removeEventListener(eventType, callback) {
    if (this.listeners.has(eventType)) {
      const callbacks = this.listeners.get(eventType);
      const index = callbacks.indexOf(callback);
      if (index > -1) {
        callbacks.splice(index, 1);
      }
    }
  }

  handleMessage(data) {
    const { type } = data;
    
    // This is the single, correct way to dispatch an event.
    // The previous implementation had a redundant switch statement which caused
    // events to be handled twice.
    if (this.listeners.has(type)) {
      this.listeners.get(type).forEach(callback => {
        try {
          callback(data);
        } catch (error) {
          console.error(`Error in WebSocket event callback for type ${type}:`, error);
        }
      });
    } else {
      console.log('Unhandled message type:', type);
    }
  }

  generateClientId() {
    return 'client_' + Math.random().toString(36).substr(2, 9) + '_' + Date.now();
  }

  isConnected() {
    return this.socket && this.socket.readyState === WebSocket.OPEN;
  }
}

// Create singleton instance
const websocketService = new WebSocketService();

export default websocketService;