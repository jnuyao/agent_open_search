import React, { useState, useEffect, useRef } from 'react';
import {
  Container,
  Paper,
  Box,
  TextField,
  Button,
  Typography,
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
  Avatar,
  LinearProgress,
  Card,
  CardContent,
  Chip,
  IconButton,
  Divider,
} from '@mui/material';
import {
  Send as SendIcon,
  Person as PersonIcon,
  SmartToy as BotIcon,
  Search as SearchIcon,
  Pause as PauseIcon,
  Stop as StopIcon,
} from '@mui/icons-material';
import websocketService from '../services/websocket';
import { pauseResearch, cancelResearch } from '../services/api';
import { useCallback } from 'react';

const Research = () => {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isConnected, setIsConnected] = useState(websocketService.isConnected());
  const [currentSession, setCurrentSession] = useState(null);
  const [researchProgress, setResearchProgress] = useState(0);
  const [researchStep, setResearchStep] = useState('');
  const [isResearching, setIsResearching] = useState(false);
  const messagesEndRef = useRef(null);
  const processedMessageIds = useRef(new Set());
  const initialMessageSent = useRef(false);

  const handleConnected = useCallback(() => {
    setIsConnected(true);
  }, []);

  const handleDisconnected = useCallback(() => {
    setIsConnected(false);
  }, []);

  const handleChatStreamStart = useCallback((data) => {
    const { message_id, timestamp } = data;
    const newMessage = {
      id: message_id, // Use the server-provided ID for streaming
      type: 'assistant',
      content: '', // Start with empty content
      timestamp: new Date(timestamp),
    };
    setMessages(prev => [...prev, newMessage]);
  }, []);

  const handleChatStreamChunk = useCallback((data) => {
    const { message_id, chunk } = data;
    setMessages(prev =>
      prev.map(msg =>
        msg.id === message_id
          ? { ...msg, content: msg.content + chunk }
          : msg
      )
    );
  }, []);

  const handleChatStreamEnd = useCallback((data) => {
    // Optional: Can add logic here, e.g., mark message as complete
    console.log('Stream ended for message:', data.message_id);
  }, []);

  const handleResearchStarted = useCallback((data) => {
    const messageId = `${data.session_id}-started`;
    if (processedMessageIds.current.has(messageId)) {
      console.warn('Duplicate research_started event detected, ignoring.');
      return;
    }
    processedMessageIds.current.add(messageId);

    setCurrentSession(data.session_id);
    setIsResearching(true);
    setResearchProgress(0);
    setMessages(prev => [...prev, {
      id: messageId,
      type: 'assistant',
      content: '🔍 Research session started! I\'m now gathering information from multiple sources...',
      timestamp: new Date()
    }]);
    // The onResearchStart prop is no longer needed as App.js handles this globally.
  }, []);

  const handleResearchProgress = useCallback((data) => {
    // Create a more unique ID for progress updates to prevent duplicates
    const messageId = `${data.session_id}-${data.stage}-${data.progress}-${data.timestamp}`;
    if (processedMessageIds.current.has(messageId)) {
      console.warn('Duplicate progress message detected, ignoring:', messageId);
      return;
    }
    processedMessageIds.current.add(messageId);

    setResearchProgress(data.progress);
    setResearchStep(data.step);
    
    if (data.progress === 100) {
      setIsResearching(false);
      setMessages(prev => [...prev, {
        id: messageId,
        type: 'assistant',
        content: '🎉 Research completed! I\'ve generated a comprehensive report for you. You can view it in the Reports section.',
        timestamp: new Date()
      }]);
    }
  }, []);

  useEffect(() => {
    // The WebSocket connection is now managed globally by App.js.
    // This component just needs to add its page-specific listeners.
    websocketService.addEventListener('connected', handleConnected);
    websocketService.addEventListener('disconnected', handleDisconnected);
    websocketService.addEventListener('chat_stream_start', handleChatStreamStart);
    websocketService.addEventListener('chat_stream_chunk', handleChatStreamChunk);
    websocketService.addEventListener('chat_stream_end', handleChatStreamEnd);
    websocketService.addEventListener('research_progress', handleResearchProgress);
    websocketService.addEventListener('research_started', handleResearchStarted);

    if (!initialMessageSent.current) {
      // Manually create the initial message object
      setMessages(prev => [...prev, {
        id: 'initial-greeting',
        type: 'assistant',
        content: 'Hello! I\'m your DeepResearch Agent. Ask me anything you\'d like to research, and I\'ll provide comprehensive analysis and reports.',
        timestamp: new Date()
      }]);
      initialMessageSent.current = true;
    }

    // This cleanup function is crucial for React's StrictMode.
    return () => {
      // Clean up all listeners when the component unmounts.
      websocketService.removeEventListener('connected', handleConnected);
      websocketService.removeEventListener('disconnected', handleDisconnected);
      websocketService.removeEventListener('chat_stream_start', handleChatStreamStart);
      websocketService.removeEventListener('chat_stream_chunk', handleChatStreamChunk);
      websocketService.removeEventListener('chat_stream_end', handleChatStreamEnd);
      websocketService.removeEventListener('research_progress', handleResearchProgress);
      websocketService.removeEventListener('research_started', handleResearchStarted);
    };
  }, [handleChatStreamStart, handleChatStreamChunk, handleChatStreamEnd, handleResearchProgress, handleResearchStarted, handleConnected, handleDisconnected]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || !isConnected) return;

    const userMessage = inputMessage.trim();
    // Manually create the user message object
    setMessages(prev => [...prev, {
      id: Date.now(),
      type: 'user',
      content: userMessage,
      timestamp: new Date()
    }]);
    setInputMessage('');

    // Check if this looks like a research request
    const researchKeywords = ['research', 'analyze', 'study', 'investigate', 'report on', 'tell me about'];
    const isResearchRequest = researchKeywords.some(keyword => 
      userMessage.toLowerCase().includes(keyword)
    );

    if (isResearchRequest && !isResearching) {
      // Send a message via WebSocket to start the research.
      // This correctly triggers the new orchestrator_v2 on the backend.
      setMessages(prev => [...prev, {
        id: Date.now(),
        type: 'assistant',
        content: 'Got it. Starting a new research session for you...',
        timestamp: new Date()
      }]);
      websocketService.startResearch(userMessage);
      // The backend will respond with 'research_started' and 'research_progress'
      // events, which are already handled by the component.
    } else {
      // Send regular chat message via WebSocket
      websocketService.sendChatMessage(userMessage);
    }
  };

  const handleKeyPress = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      handleSendMessage();
    }
  };

  const handlePauseResearch = async () => {
    if (currentSession) {
      try {
        await pauseResearch(currentSession);
        setMessages(prev => [...prev, {
          id: Date.now(),
          type: 'assistant',
          content: '⏸️ Research paused. You can resume it anytime.',
          timestamp: new Date()
        }]);
      } catch (error) {
        console.error('Failed to pause research:', error);
      }
    }
  };


  const handleStopResearch = async () => {
    if (currentSession) {
      try {
        await cancelResearch(currentSession);
        setIsResearching(false);
        setResearchProgress(0);
        setCurrentSession(null);
        setMessages(prev => [...prev, {
          id: Date.now(),
          type: 'assistant',
          content: '🛑 Research cancelled. Feel free to start a new research session anytime.',
          timestamp: new Date()
        }]);
      } catch (error) {
        console.error('Failed to cancel research:', error);
      }
    }
  };

  return (
    <Container maxWidth="lg" sx={{ height: 'calc(100vh - 120px)', display: 'flex', flexDirection: 'column' }}>
      <Box sx={{ mb: 2 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Research Assistant
        </Typography>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Chip
            label={isConnected ? 'Connected' : 'Disconnected'}
            color={isConnected ? 'success' : 'error'}
            size="small"
          />
          {isResearching && (
            <Chip
              label="Researching..."
              color="primary"
              size="small"
              icon={<SearchIcon />}
            />
          )}
        </Box>
      </Box>

      {/* Research Progress */}
      {isResearching && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
              <Typography variant="h6">Research Progress</Typography>
              <Box sx={{ display: 'flex', gap: 1 }}>
                <IconButton onClick={handlePauseResearch} size="small">
                  <PauseIcon />
                </IconButton>
                <IconButton onClick={handleStopResearch} size="small" color="error">
                  <StopIcon />
                </IconButton>
              </Box>
            </Box>
            <LinearProgress 
              variant="determinate" 
              value={researchProgress} 
              sx={{ mb: 1, height: 8, borderRadius: 4 }}
            />
            <Typography variant="body2" color="text.secondary">
              {researchStep || 'Initializing research...'}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              {researchProgress}% complete
            </Typography>
          </CardContent>
        </Card>
      )}

      {/* Chat Messages */}
      <Paper sx={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <Box sx={{ flex: 1, overflow: 'auto', p: 1 }}>
          <List>
            {messages.map((message) => (
              <ListItem key={message.id} alignItems="flex-start">
                <ListItemAvatar>
                  <Avatar sx={{ bgcolor: message.type === 'user' ? 'primary.main' : 'secondary.main' }}>
                    {message.type === 'user' ? <PersonIcon /> : <BotIcon />}
                  </Avatar>
                </ListItemAvatar>
                <ListItemText
                  primary={
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Typography variant="subtitle2">
                        {message.type === 'user' ? 'You' : 'Research Agent'}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {message.timestamp.toLocaleTimeString()}
                      </Typography>
                    </Box>
                  }
                  secondary={
                    <Typography
                      variant="body1"
                      sx={{
                        mt: 1,
                        whiteSpace: 'pre-wrap',
                        wordBreak: 'break-word',
                      }}
                    >
                      {message.content}
                    </Typography>
                  }
                />
              </ListItem>
            ))}
          </List>
          <div ref={messagesEndRef} />
        </Box>

        <Divider />

        {/* Message Input */}
        <Box sx={{ p: 2 }}>
          <Box sx={{ display: 'flex', gap: 1 }}>
            <TextField
              fullWidth
              multiline
              maxRows={4}
              placeholder="Ask me to research anything... (e.g., 'Research the latest developments in AI')"
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyPress={handleKeyPress}
              disabled={!isConnected}
              variant="outlined"
              size="small"
            />
            <Button
              variant="contained"
              onClick={handleSendMessage}
              disabled={!inputMessage.trim() || !isConnected}
              sx={{ minWidth: 'auto', px: 2 }}
            >
              <SendIcon />
            </Button>
          </Box>
          <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
            💡 Tip: Ask me to research any topic and I'll gather comprehensive information from multiple sources
          </Typography>
        </Box>
      </Paper>
    </Container>
  );
};

export default Research;