class FakeFileMixin:
    def setup_file(self):
        self.file_calls = []
        self.file_name = ""
        self.file_dirty = False
        self.file_result = (True, "Saved model.blend in Documents")

    def file_state(self):
        return {"name": self.file_name, "dirty": self.file_dirty}

    def file_op(self, name):
        self.file_calls.append(name)
        return self.file_result
