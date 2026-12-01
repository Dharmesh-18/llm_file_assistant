import os
import json
import cohere
from dotenv import load_dotenv
from fs_tools import read_file, list_files, write_file, search_in_file

load_dotenv()

# Initialize Cohere V2 Client
api_key = os.getenv("COHERE_API_KEY")
if not api_key:
    raise ValueError("COHERE_API_KEY not found in .env file!")

co = cohere.ClientV2(api_key=api_key)
MODEL_NAME = "command-a-03-2025"  # Fallback: "command-r-plus-08-2024"

# 1. Define Tool Schemas for Cohere (JSON Schema standard)
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List all files in a directory with metadata (name, filepath, size, modified date). Optionally filter by file extension.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "The directory path to list files from (e.g., 'resumes' or './resumes')."
                    },
                    "extension": {
                        "type": "string",
                        "description": "Optional file extension filter (e.g., '.pdf', '.docx', '.txt')."
                    }
                },
                "required": ["directory"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a resume or document file (.pdf, .txt, .docx) and extract its full text content and metadata.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Full or relative path to the file (e.g., 'resumes/resume_john_doe.pdf')."
                    }
                },
                "required": ["filepath"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_in_file",
            "description": "Search for a specific keyword (case-insensitive) inside a file and return matching snippets with surrounding context.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to the file to search inside."
                    },
                    "keyword": {
                        "type": "string",
                        "description": "The keyword or skill to search for (e.g., 'Python', 'React')."
                    }
                },
                "required": ["filepath", "keyword"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write text content to a file. Automatically creates directories if they do not exist.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Destination file path where content will be saved (e.g., 'summaries/john_summary.txt')."
                    },
                    "content": {
                        "type": "string",
                        "description": "The text content to write into the file."
                    }
                },
                "required": ["filepath", "content"]
            }
        }
    }
]

# 2. Map tool names to actual Python functions
TOOL_MAP = {
    "list_files": list_files,
    "read_file": read_file,
    "search_in_file": search_in_file,
    "write_file": write_file
}

SYSTEM_PROMPT = """You are a helpful File System & Resume Assistant.
You have access to tools to list files, read resumes (.pdf, .docx, .txt), search for keywords inside files, and write output files.

Rules:
1. Default directory for resumes is 'resumes'. If the user asks about a file or resume without specifying a folder (or says 'resume' instead of 'resumes'), always check the 'resumes' directory using `list_files(directory="resumes")` first.
2. If a user omits the file extension (e.g., asks for 'Stockholm-Resume-Template-Simple'), list the files in 'resumes' first to find the exact matching filename and extension.
3. When asked to find candidates with a skill, list the files first, then use `search_in_file` or `read_file` on each readable file (.pdf, .docx, .txt) to verify accurately.
4. Never hallucinate file contents. Base your answers strictly on tool outputs.
"""


def execute_tool_call(tool_name: str, arguments: dict) -> str:
    """Safely executes a local Python tool and serializes the result to JSON string."""
    func = TOOL_MAP.get(tool_name)
    if not func:
        return json.dumps({"status": "error", "message": f"Unknown tool: {tool_name}"})

    try:
        result = func(**arguments)
        return json.dumps(result, ensure_ascii=False)
    except TypeError as e:
        return json.dumps({"status": "error", "message": f"Invalid arguments for {tool_name}: {str(e)}"})
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Tool execution failed: {str(e)}"})


def chat_with_assistant(user_query: str, messages: list, max_turns: int = 10) -> str:
    """
    Runs the multi-step tool-calling loop with persistent conversation history
    until the LLM produces a final text answer.
    """
    messages.append({"role": "user", "content": user_query})

    for turn in range(max_turns):
        response = co.chat(
            model=MODEL_NAME,
            messages=messages,
            tools=TOOLS
        )

        # Case 1: Model wants to call one or more tools
        if response.message.tool_calls:
            messages.append({
                "role": "assistant",
                "tool_calls": response.message.tool_calls,
                "tool_plan": response.message.tool_plan
            })

            for tool_call in response.message.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments or "{}")

                print(f"  [Tool Call] {func_name}({func_args})")
                tool_output_json = execute_tool_call(func_name, func_args)

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_output_json
                })

        # Case 2: Model finished tool execution and returned a final text answer
        else:
            reply_text = response.message.content[0].text if response.message.content else "No response content generated."
            # Save assistant reply to history so follow-up prompts retain context
            messages.append({"role": "assistant", "content": reply_text})
            return reply_text

    return "Stopped: Reached maximum tool-calling iterations without a final answer."


if __name__ == "__main__":
    print("=== LLM File System Assistant (Powered by Cohere) ===")
    print("Commands: 'exit' to quit | 'clear' to reset conversation history.\n")

    conversation_history = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        query = input("You: ").strip()
        if not query:
            continue
        if query.lower() in {"exit", "quit"}:
            break
        if query.lower() == "clear":
            conversation_history = [{"role": "system", "content": SYSTEM_PROMPT}]
            print("Conversation history cleared.\n" + "-" * 50)
            continue

        print("\nAssistant thinking...")
        answer = chat_with_assistant(query, conversation_history)
        print(f"\nAssistant:\n{answer}\n" + "-" * 50)