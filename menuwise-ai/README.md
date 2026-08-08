# 🚀 MenuWise AI - Complete Restaurant Management Platform

## Overview

MenuWise AI is a professional, multi-tenant restaurant management platform that helps restaurants:

- **Manage menus** with AI-powered recommendations
- **Process orders** from QR codes and website embeds
- **Accept payments** via Chapa (Telebirr, CBE Birr, cards)
- **Track analytics** and revenue in real-time
- **Embed menus** on existing websites

## Features

### 🏢 Admin Dashboard
- **Multi-Tenant**: Each restaurant has its own isolated data
- **Sign Up / Login**: Restaurants can register independently
- **Light/Dark Mode**: Professional blue theme with dark mode
- **Live Charts**: Revenue trends and category distribution
- **Full CRUD**: Add, edit, delete menu items

### 👤 Customer Menu
- **AI Recommendations**: Mood-based menu suggestions
- **QR Code Ordering**: Scan and order from tables
- **Website Embed**: Add menu to any website
- **Chapa Payments**: Telebirr, CBE Birr, cards

### 🔒 Security
- JWT Authentication with HTTP-Only cookies
- Row Level Security (RLS) in PostgreSQL
- Rate limiting with Redis
- Multi-tenant data isolation

## Quick Start

### Using Docker (Recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/menuwise-ai.git
cd menuwise-ai

# Set up environment variables
cp backend/.env.example backend/.env
# Edit backend/.env with your API keys

# Start all services
docker-compose up -d

# Access the application
# Admin Dashboard: http://localhost:3000/admin
# Customer Menu: http://localhost:3000/menu
# API Docs: http://localhost:8000/docs