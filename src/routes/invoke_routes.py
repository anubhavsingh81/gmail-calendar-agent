from fastapi import APIRouter, Depends

from exceptions.error_mapping import map_agent_errors
from models.invoke_models import InvokeRequest, InvokeResponse
from routes.dependencies import get_agent_graph
from service.agent_service import AgentService

router = APIRouter()


@router.post("/invoke", response_model=InvokeResponse)
@map_agent_errors
async def invoke(request: InvokeRequest, agent_graph=Depends(get_agent_graph)):
    thread_id, reply = AgentService.invoke(
        agent_graph,
        user_id=request.user_id,
        message=request.message,
        thread_id=request.thread_id,
    )

    return InvokeResponse(thread_id=thread_id, reply=reply)
