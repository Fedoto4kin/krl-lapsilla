class NavigationStack:
    def __init__(self):
        self.stack = []

    def push(self, screen_name):
        self.stack.append(screen_name)

    def pop(self):
        if len(self.stack) > 1:
            self.stack.pop()
            return self.stack[-1]
        return None  # уже на корневом экране

    def current(self):
        return self.stack[-1] if self.stack else None

    def reset(self, root):
        self.stack = [root]
