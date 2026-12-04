# Blaster Bee

A local AI workspace for debating a brief, simulating stakeholder reactions and generating a single-page HTML prototype. Use “Add findings to brief” to carry results into the next tool. Council and simulation each send four model requests. Building sends one. Your model provider receives the brief.

Requires Python 3.9+ and a chat-completions-compatible endpoint. No package installation required. In Windows PowerShell:

    $env:MODEL_API_KEY = "your-provider-key"
    $env:MODEL_NAME = "your-model-id"
    python app.py

Open http://127.0.0.1:8060. For a local model, set MODEL_BASE_URL to its API root (for example http://127.0.0.1:11434/v1) and MODEL_NAME to an installed chat model. The default endpoint is OpenAI. Keep the terminal open while using the app.
