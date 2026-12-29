// Prints the Authorization header for the "github" MCP server (headersHelper in .mcp.json).
// The token comes from github_token in config.yml.
const fs = require('fs');
const path = require('path');

const file = path.join(__dirname, '..', '..', 'config.yml');
let text = '';
try {
  text = fs.readFileSync(file, 'utf8');
} catch {
  console.error(`Cannot read ${file}. Copy config.example.yml to config.yml and add your token.`);
  process.exit(1);
}
const token = (text.match(/^github_token:[ \t]*["']?([A-Za-z0-9_]+)/m) || [])[1];
if (!token) {
  console.error('github_token is empty or missing in config.yml.');
  process.exit(1);
}
console.log(JSON.stringify({ Authorization: `Bearer ${token}` }));
