class MockAgent:
    def __init__(self):
        self.responses = {
            "What is 2 + 2?": "4",
            "What is 12 multiplied by 5?": "50",
            "What is the capital of India?": "New Delhi",
            "Reverse the string hello.": "olleh",
            "Is 17 an even number? Answer Yes or No.": "Yes",
        }

    def run(self, prompt: str) -> str:
        return self.responses.get(prompt, "Unknown")