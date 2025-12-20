#!/usr/bin/env python3
"""
Simple Agent endpoint client test script
Demonstrates how to interact with the Agent endpoint using SSE (Server-Sent Events)
"""

import requests
import json
import sys
from typing import Optional

def test_agent_endpoint(
    url: str = "http://localhost:5020/agent",
    message: str = "Hello, what can you help me with?",
    thread_id: Optional[str] = None
):
    """
    Test the Agent endpoint by sending a message and streaming the response
    
    Args:
        url: Agent endpoint URL
        message: Message to send to the agent
        thread_id: Optional thread ID for conversation context
    """
    
    # Prepare request payload
    payload = {
        "messages": [
            {"role": "user", "content": message}
        ]
    }
    
    if thread_id:
        payload["threadId"] = thread_id
    
    print(f"🚀 Connecting to Agent endpoint: {url}")
    print(f"📝 Sending message: {message}")
    if thread_id:
        print(f"🔗 Thread ID: {thread_id}")
    print("\n" + "="*60 + "\n")
    
    try:
        # Send POST request with streaming enabled
        response = requests.post(
            url,
            json=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "text/event-stream"
            },
            stream=True,
            timeout=60
        )
        
        # Check response status
        if response.status_code != 200:
            print(f"❌ Error: HTTP {response.status_code}")
            print(response.text)
            return
        
        print("📡 Streaming response:\n")
        
        # Process Server-Sent Events
        for line in response.iter_lines(decode_unicode=True):
            if line:
                # SSE format: "event: event_name\ndata: json_data\n\n"
                if line.startswith("event:"):
                    event_type = line.split(":", 1)[1].strip()
                    print(f"🎯 Event: {event_type}")
                elif line.startswith("data:"):
                    data = line.split(":", 1)[1].strip()
                    try:
                        data_obj = json.loads(data)
                        if "delta" in data_obj:
                            # Print text content without newline for streaming effect
                            print(data_obj["delta"], end="", flush=True)
                        else:
                            print(f"   Data: {json.dumps(data_obj, indent=2)}")
                    except json.JSONDecodeError:
                        print(f"   Data: {data}")
        
        print("\n\n" + "="*60)
        print("✅ Stream completed successfully")
        
    except requests.exceptions.ConnectionError:
        print(f"❌ Connection error: Could not connect to {url}")
        print("   Make sure the server is running: make run")
    except requests.exceptions.Timeout:
        print(f"❌ Timeout: Request took longer than 60 seconds")
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"❌ Error: {str(e)}")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Test Agent endpoint with streaming chat",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic test
  python scripts/test_agui_client.py
  
  # Custom message
  python scripts/test_agui_client.py --message "Analyze this data for me"
  
  # With thread ID for conversation context
  python scripts/test_agui_client.py --thread-id "conversation-123"
  
  # Custom server URL
  python scripts/test_agui_client.py --url "http://localhost:8080/agent"
        """
    )
    
    parser.add_argument(
        "--url",
        default="http://localhost:5020/agent",
        help="Agent endpoint URL (default: http://localhost:5020/agent)"
    )
    parser.add_argument(
        "--message",
        "-m",
        default="Hello, what can you help me with?",
        help="Message to send to the agent"
    )
    parser.add_argument(
        "--thread-id",
        "-t",
        help="Thread ID for conversation context (optional)"
    )
    
    args = parser.parse_args()
    
    test_agent_endpoint(
        url=args.url,
        message=args.message,
        thread_id=args.thread_id
    )


if __name__ == "__main__":
    main()
