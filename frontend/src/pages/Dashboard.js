import React, { useState, useEffect } from 'react';
import {
  Container,
  Typography,
  Grid,
  Card,
  CardContent,
  Box,
  Button,
  Paper,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Chip,
} from '@mui/material';
import {
  Search as SearchIcon,
  Assignment as ReportIcon,
  TrendingUp as TrendingIcon,
  AccessTime as TimeIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { getReports } from '../services/api';

const Dashboard = ({ sessions }) => {
  const navigate = useNavigate();
  const [recentReports, setRecentReports] = useState([]);
  const [stats, setStats] = useState({
    totalReports: 0,
    activeSessions: 0,
    completedResearch: 0,
  });

  useEffect(() => {
    const loadReportsData = async () => {
      try {
        const reportsResponse = await getReports();
        const reports = reportsResponse.data.reports || [];
        setRecentReports(reports.slice(0, 5));
        setStats(prevStats => ({ ...prevStats, totalReports: reports.length }));
      } catch (error) {
        console.error('Error loading reports data:', error);
      }
    };
    loadReportsData();
  }, []);

  useEffect(() => {
    if (sessions) {
      const terminalStatuses = ['completed', 'failed', 'cancelled', 'completed_with_issues'];
      const activeSessions = sessions.filter(s => !terminalStatuses.includes(s.status));
      const completedSessions = sessions.filter(s => s.status === 'completed');

      setStats(prevStats => ({
        ...prevStats,
        activeSessions: activeSessions.length,
        completedResearch: completedSessions.length,
      }));
    }
  }, [sessions]);

  const getStatusColor = (status) => {
    switch (status) {
      case 'active': return 'primary';
      case 'completed': return 'success';
      case 'paused': return 'warning';
      case 'failed': return 'error';
      default: return 'default';
    }
  };

  return (
    <Container maxWidth="lg">
      <Box sx={{ mb: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Welcome to DeepResearch Agent
        </Typography>
        <Typography variant="subtitle1" color="text.secondary">
          Your AI-powered research assistant for comprehensive analysis and reporting
        </Typography>
      </Box>

      {/* Quick Actions */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <SearchIcon sx={{ mr: 1, color: 'primary.main' }} />
                <Typography variant="h6">Start New Research</Typography>
              </Box>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Begin a comprehensive research session on any topic
              </Typography>
              <Button
                variant="contained"
                fullWidth
                onClick={() => navigate('/research')}
              >
                Start Research
              </Button>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <ReportIcon sx={{ mr: 1, color: 'primary.main' }} />
                <Typography variant="h6">View Reports</Typography>
              </Box>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Access your generated research reports and findings
              </Typography>
              <Button
                variant="outlined"
                fullWidth
                onClick={() => navigate('/reports')}
              >
                View Reports
              </Button>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Statistics */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3, textAlign: 'center' }}>
            <TrendingIcon sx={{ fontSize: 40, color: 'primary.main', mb: 1 }} />
            <Typography variant="h4" component="div">
              {stats.totalReports}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Total Reports
            </Typography>
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3, textAlign: 'center' }}>
            <SearchIcon sx={{ fontSize: 40, color: 'warning.main', mb: 1 }} />
            <Typography variant="h4" component="div">
              {stats.activeSessions}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Active Sessions
            </Typography>
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3, textAlign: 'center' }}>
            <ReportIcon sx={{ fontSize: 40, color: 'success.main', mb: 1 }} />
            <Typography variant="h4" component="div">
              {stats.completedResearch}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Completed Research
            </Typography>
          </Paper>
        </Grid>
      </Grid>

      {/* Recent Activity */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Recent Reports
              </Typography>
              {recentReports.length > 0 ? (
                <List>
                  {recentReports.map((report) => (
                    <ListItem key={report.id} divider>
                      <ListItemIcon>
                        <ReportIcon />
                      </ListItemIcon>
                      <ListItemText
                        primary={report.title}
                        secondary={new Date(report.created_at).toLocaleDateString()}
                      />
                    </ListItem>
                  ))}
                </List>
              ) : (
                <Typography variant="body2" color="text.secondary">
                  No reports yet. Start your first research session!
                </Typography>
              )}
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Recent Research Sessions
              </Typography>
              {sessions && sessions.length > 0 ? (
                <List>
                  {sessions.map((session) => (
                    <ListItem key={session.id} divider>
                      <ListItemIcon>
                        <TimeIcon />
                      </ListItemIcon>
                      <ListItemText
                        primary={session.query}
                        secondary={
                          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                            <Chip
                              label={session.status}
                              size="small"
                              color={getStatusColor(session.status)}
                            />
                            <Typography variant="caption">
                              {session.progress}% complete
                            </Typography>
                          </Box>
                        }
                      />
                    </ListItem>
                  ))}
                </List>
              ) : (
                <Typography variant="body2" color="text.secondary">
                  No research sessions yet. Start researching now!
                </Typography>
              )}
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Container>
  );
};

export default Dashboard;