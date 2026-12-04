from . import file_ops


class FileScene:
    def file_state(self):
        return file_ops.state()

    def file_op(self, name):
        return file_ops.run(name)
