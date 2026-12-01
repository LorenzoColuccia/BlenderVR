BUTTONS = {"a": "edit.undo", "b": "edit.redo"}


class HistoryTool:
    def __init__(self, commands, busy):
        self.commands = commands
        self.busy = busy
        self.ignored = 0

    def update(self, frame, events):
        rest = []
        for event in events:
            command = BUTTONS.get(event.button)
            if command is None:
                rest.append(event)
                continue
            if event.pressed:
                if self.busy():
                    self.ignored += 1
                else:
                    self.commands.run(command)
        return rest

    def cancel(self):
        return None

    def view(self):
        return {}
