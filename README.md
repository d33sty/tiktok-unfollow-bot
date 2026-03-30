# TikTok Unfollow Bot

Automated tool to unfollow users on TikTok using pixel color analysis. The bot works by analyzing a vertical column of pixels to detect follow buttons and automatically unfollow users at a natural, human-like speed.

## Features

- **Pixel-based detection** - Works by analyzing colors, independent of HTML structure
- **Hover-aware** - Detects both normal and hover states of buttons
- **Auto-restart** - Automatically restarts every 40 iterations to maintain stability
- **Human-like speed** - Optimized timing to avoid detection
- **Configuration persistence** - Saves calibration settings for future use
- **Keyboard controls** - Simple hotkey interface

## Requirements

- Python 3.7 or higher
- Windows / macOS / Linux
- TikTok open in browser with follow list visible

## Installation

1. Clone or download this repository
2. Install dependencies:

```bash
pip install -r requirements.txt