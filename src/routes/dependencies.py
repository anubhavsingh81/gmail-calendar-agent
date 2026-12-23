from fastapi import HTTPException, Request


def get_agent_graph(request: Request):
    """
    Shared readiness check for any route that needs the compiled agent
    graph off app.state. Add this as a dependency instead of repeating the
    getattr/None-check per route.
    """
    agent_graph = getattr(request.app.state, "agent_graph", None)
    if agent_graph is None:
        raise HTTPException(status_code=503, detail="Agent is not ready yet")
    return agent_graph
