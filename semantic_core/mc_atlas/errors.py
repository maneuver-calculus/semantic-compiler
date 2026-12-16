"""Errors safe to report without disclosing input content or workstation paths."""


class MappingError(ValueError):
    def __init__(self, code, stage, exit_code=4):
        self.code, self.stage, self.exit_code = code, stage, exit_code
        super().__init__(code, stage)

    def diagnostic(self):
        return {"code": self.code, "stage": self.stage}
