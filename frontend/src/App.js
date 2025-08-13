import React, { useState, useEffect, useCallback } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { Box } from '@mui/material';
import { v4 as uuidv4 } from 'uuid';

import Navbar from './components/Navbar';
import Dashboard from './pages/Dashboard';
import Research from './pages/Research';
import Reports from './pages/Reports';
import { getResearchSessions } from './services/api';
import websocketService from './services/websocket';

// Create Material-UI theme
const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
    background: {
      default: '#f5f5f5',
    },
  },
  typography: {
    fontFamily: '"Roboto", "Helvetica", "Arial", sans-serif',
    h4: {
      fontWeight: 600,
    },
    h6: {
      fontWeight: 500,
    },
  },
  components: {
    MuiCard: {
      styleOverrides: {
        root: {
          boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
          borderRadius: 12,
        },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          textTransform: 'none',
          fontWeight: 500,
        },
      },
    },
  },
});

function App() {
  const [sessions, setSessions] = useState([]);
  const [clientId] = useState(`client_${uuidv4().replace(/-/g, '')}`);

  const fetchSessions = useCallback(async () => {
    try {
      const response = await getResearchSessions();
      setSessions(response.data.sessions || []);
    } catch (error) {
      console.error("Failed to fetch sessions:", error);
      setSessions([]);
    }
  }, []);

  useEffect(() => {
    // Establish WebSocket connection for the entire application lifecycle
    websocketService.connect(clientId);
    
    fetchSessions(); // Fetch on initial load

    // This global listener ensures that the session list is always up-to-date,
    // regardless of which page the user is currently viewing.
    const handleResearchStarted = () => {
      console.log("Global listener: research_started event received. Refreshing sessions.");
      fetchSessions();
    };

    websocketService.addEventListener('research_started', handleResearchStarted);

    // Cleanup on component unmount
    return () => {
      websocketService.removeEventListener('research_started', handleResearchStarted);
      // The WebSocket connection should remain open for the entire application lifecycle.
      // We only remove the event listener to prevent memory leaks on component re-renders.
    };
  }, [fetchSessions, clientId]);

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Router>
        <Box sx={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
          <Navbar />
          <Box component="main" sx={{ flexGrow: 1, bgcolor: 'background.default', p: 3 }}>
            <Routes>
              <Route path="/" element={<Dashboard sessions={sessions} />} />
              {/* Pass the global clientId to the Research component */}
              <Route path="/research" element={<Research clientId={clientId} />} />
              <Route path="/reports" element={<Reports />} />
            </Routes>
          </Box>
        </Box>
      </Router>
    </ThemeProvider>
  );
}

export default App;