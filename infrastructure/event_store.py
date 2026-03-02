import json
import os
from domain.models import Event

class EventStore:
    def __init__(self, file_path: str = "events.jsonl"):
        self.file_path = file_path
        if not os.path.exists(self.file_path):
            open(self.file_path, 'a').close()

    def append(self, event: Event) -> bool:

        with open(self.file_path, 'r') as f:
            for line in f:
                if line.strip():
                    existing_event = json.loads(line)
                    if existing_event.get('event_id') == str(event.event_id):
                        return False
        
        json_line = event.model_dump_json()
        
        with open(self.file_path, 'a') as f:
            f.write(json_line + '\n')
        
        return True

    def load_all(self) -> list[Event]:
        events = []
        with open(self.file_path, 'r') as f:
            for line in f:
                if line.strip(): 
                    event = Event.model_validate_json(line)
                    events.append(event)
        return events