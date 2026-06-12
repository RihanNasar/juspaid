from pydantic import BaseModel, Field
from typing import List, Optional

class TextMessage(BaseModel):
    body: str

class AudioMessage(BaseModel):
    id: str
    mime_type: Optional[str] = None

class ButtonReply(BaseModel):
    id: str
    title: Optional[str] = None

class InteractiveMessage(BaseModel):
    type: str
    button_reply: Optional[ButtonReply] = None

class Message(BaseModel):
    from_: str = Field(alias="from")
    id: str
    type: str
    text: Optional[TextMessage] = None
    audio: Optional[AudioMessage] = None
    voice: Optional[AudioMessage] = None
    interactive: Optional[InteractiveMessage] = None

class Value(BaseModel):
    messages: Optional[List[Message]] = []

class Change(BaseModel):
    field: str
    value: Value

class Entry(BaseModel):
    changes: List[Change]

class WebhookPayload(BaseModel):
    object: str
    entry: List[Entry]
