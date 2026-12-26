from langchain_ollama import ChatOllama
from dotenv import load_dotenv

load_dotenv()

def pick_llm(level: str):
    """
    Picks the appropriate local Ollama LLM based on the required computational level.
    All models are kept under 5GB for peak efficiency on standard hardware.

    Args:
        level (str): The level of the question, can be "low", "medium", "high", or "reasoning".

    Returns:
        ChatOllama: The local LLM instance to be used.
    """
    level_lower = level.lower()

    if level_lower == "low":
        # Ultra lightweight, sub-second latency
        llm = ChatOllama(
            num_ctx=8192,
            # model="llama3.2:1b",
            # model="llama3.1",
            model="qwen2.5:7b",
            temperature=0
        )
    elif level_lower == "medium":
        # Generalist balanced baseline, exceptional for basic structured data parsing
        llm = ChatOllama(
            num_ctx=8192,
            # model="llama3.1",
            # model="qwen3.5:9b",
            model="qwen2.5:7b",
            temperature=0
        )
    elif level_lower == "high":
        # Advanced code-focused model optimized for heavy structural syntax mapping
        llm = ChatOllama(
            num_ctx=8192,
            # model="qwen2.5-coder:7b",
            model="qwen3.5:9b",
            reasoning=False,
            temperature=0
        )
    elif level_lower == "reasoning":
        # Used for routing and tool calling
        llm = ChatOllama(
            num_ctx=8192,
            # model="qwen2.5:7b",
            model="qwen3.5:9b",
            # model="qwen2.5:7b",
            temperature=0
        )
    else:
        raise ValueError(f"Unsupported local execution level: {level}")

    return llm

if __name__ == "__main__":
    try:
        llm_obj = pick_llm("reasoning")
        print("Testing local 'reasoning' tier...")
        response = llm_obj.invoke("What is the capital of France?")
        print(response.content)
    except Exception as e:
        print(f"Execution Error: {e}")
        print("Verify your Ollama agent is active in your system tray!")
