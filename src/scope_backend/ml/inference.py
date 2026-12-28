from scope_backend.ml.registry import ModelRegistry


class InferenceUnavailableError(RuntimeError):
    pass


class InferenceService:
    def __init__(self, registry: ModelRegistry | None = None) -> None:
        self.registry = registry or ModelRegistry()

    def require_available(self) -> None:
        model_status = self.registry.status()
        if model_status.state != "approved_for_deployment":
            raise InferenceUnavailableError(
                f"Model inference is unavailable: {model_status.reason}"
            )
