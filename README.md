# NBA Stats Agent

An AI-powered NBA stats assistant built with FastAPI (backend) and React (frontend).  
It answers real basketball questions using structured NBA API tools, caching, and a lightweight RAG layer for stat explanations.

## Overview

This project combines deterministic NBA stats tools with AI-based routing and a glossary retrieval system. It is designed to answer common fan and analytics questions quickly and reliably.


## Features

- Natural language NBA Q&A
- Player and team search with alias handling
- Scoreboard and box score queries
- Player and team game logs
- League-wide season stats
- TTL-based caching for performance
- RAG glossary for advanced stat definitions

## RAG Glossary

The project includes a lightweight Retrieval-Augmented Generation layer for basketball terminology and advanced metrics.

When users ask explanation-based questions such as:
- What is TS%?
- Explain usage rate.
- What does ORtg mean?

The system retrieves relevant glossary entries and generates a grounded response. This ensures consistent and accurate explanations for advanced stats.

## Tech Stack

Backend:
- Python
- FastAPI
- nba_api
- In-memory TTL cache

Frontend:
- React (Vite)

AI Layer:
- Tool-based routing for structured stat queries
- RAG retrieval for glossary explanations
- Gemini for Analysis Based questions