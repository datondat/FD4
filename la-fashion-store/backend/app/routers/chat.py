"""REST and WebSocket endpoints for real-time product consultations."""
from collections import defaultdict

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder

from ..services.auth import auth_service, current_user
from ..services.chat import chat_service

router=APIRouter(prefix="/api/chat",tags=["Tư vấn trực tiếp"])


class ChatConnections:
    def __init__(self):
        self.by_conversation=defaultdict(set)

    def connect(self, conversation_id, websocket):
        self.by_conversation[conversation_id].add(websocket)

    def disconnect(self, conversation_id, websocket):
        sockets=self.by_conversation.get(conversation_id)
        if sockets:
            sockets.discard(websocket)
            if not sockets:
                self.by_conversation.pop(conversation_id,None)

    async def broadcast(self, conversation_id, message):
        dead=[]
        for socket in list(self.by_conversation.get(conversation_id,())):
            try:
                await socket.send_json({"type":"message","message":message})
            except Exception:
                dead.append(socket)
        for socket in dead:
            self.disconnect(conversation_id,socket)


connections=ChatConnections()


@router.post("/conversations",status_code=201)
def start_conversation(body:dict,user:dict=Depends(current_user)):
    try:
        product_id=int(body.get("product_id"))
    except (TypeError,ValueError):
        from fastapi import HTTPException
        raise HTTPException(422,"product_id không hợp lệ")
    return chat_service.start_conversation(product_id,user)


@router.get("/conversations")
def list_conversations(user:dict=Depends(current_user)):
    return chat_service.conversations(user)


@router.get("/conversations/{conversation_id}/messages")
def list_messages(conversation_id:int,user:dict=Depends(current_user)):
    return chat_service.messages(conversation_id,user)


@router.websocket("/conversations/{conversation_id}/stream")
async def chat_stream(websocket:WebSocket,conversation_id:int):
    await websocket.accept()
    try:
        hello=await websocket.receive_json()
        if hello.get("type")!="auth" or not hello.get("token"):
            await websocket.close(code=1008)
            return
        user=auth_service.authenticate_token(hello["token"])
        chat_service.conversation(conversation_id,user)
    except Exception:
        await websocket.close(code=1008)
        return
    connections.connect(conversation_id,websocket)
    try:
        await websocket.send_json({"type":"ready","conversation_id":conversation_id})
        while True:
            payload=await websocket.receive_json()
            message=chat_service.save_message(conversation_id,user,payload.get("message"))
            await connections.broadcast(conversation_id,jsonable_encoder(message))
    except WebSocketDisconnect:
        connections.disconnect(conversation_id,websocket)
    except Exception:
        connections.disconnect(conversation_id,websocket)
        try:
            await websocket.close(code=1008)
        except Exception:
            pass
