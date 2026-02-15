/**
 * Frontend Express Server
 * Serves the UI and proxies requests to the Python backend
 */

const express = require('express');
const path = require('path');
const cors = require('cors');

const app = express();
const PORT = 3000;

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.static('public'));

// Serve the main page
app.get('/', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

// Health check
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'Narrative Frontend',
    backend: 'http://localhost:5000'
  });
});

// Start server
app.listen(PORT, () => {
  console.log('='.repeat(60));
  console.log('Multi-Agent Narrative System - Frontend');
  console.log('='.repeat(60));
  console.log(`\n✓ Server running at: http://localhost:${PORT}`);
  console.log(`✓ Backend API: http://localhost:5000`);
  console.log('\nOpen your browser to: http://localhost:3000');
  console.log('\n' + '='.repeat(60) + '\n');
});