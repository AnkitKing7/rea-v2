"""REA ASCII banner and startup display."""

REA_BANNER = r"""
 ____  _____    _      __     ______  
|  _ \| ____|  / \     \ \   / /___ \ 
| |_) |  _|   / _ \     \ \ / /  __) |
|  _ <| |___ / ___ \     \ V /  / __/ 
|_| \_\_____/_/   \_\     \_/  |_____|
                                      
  Autonomous AI Engineering Terminal
"""

def print_banner(version: str = "2.0.0-ultimate") -> None:
    print(REA_BANNER)
    print(f"  Version : {version}")
    print("  Type /help for commands  |  /exit to quit")
    print("-" * 50)
