class DependencyUnavailable(RuntimeError):
    def __init__(self, stage: str):
        super().__init__("The service is temporarily unavailable. Please try again later.")
        self.stage = stage
