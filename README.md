# financial services application

This is a financial services application that evaluates customer eligibility for financial products.

## Running the Application

### Using `adk web`

1. Activate your virtual environment:
   ```
    uv init .
    uv sync
   ```
2. Run 
   ```
   ./toolbox --tools-file "tools.yaml" --address 0.0.0.0 --port 5000
   ```

3. Run qdrant and postgres using docker

4. copy .env.example
   ```
   cp .env.example
   ```

5. Start the ADK web server:
   ```
   adk web
   ```

6. Open the web interface at http://127.0.0.1:8000
