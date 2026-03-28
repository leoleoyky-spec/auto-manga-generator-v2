# Auto Manga Generator v2

AI-powered manga generator using Google Gemini with thinking mode.

## Features
- Generate professional quality manga pages from scenarios and reference images
- - Uses Gemini nano-banana-pro-preview model with thinking mode
  - - Full page generation (not panel-by-panel)
    - - Japanese vertical text, speech bubbles, and sound effects included
     
      - ## Setup
      - ```bash
        pip install -r requirements.txt
        ```

        ## Usage
        ```bash
        python -m manga_generator.cli --scenario scenario.txt --reference character.png --output output/
        ```

        ## Requirements
        - Python 3.10+
        - - Google Gemini API key (set GEMINI_API_KEY environment variable)
