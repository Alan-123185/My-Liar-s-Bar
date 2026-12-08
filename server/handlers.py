class HANDLERS:

    def __init__(self):
        self.function = {}

    def register(self, msg_type: str):
        def decorator(func):
            self.function[msg_type] = func
            return func
        return decorator

handlers = HANDLERS()




