from fastapi import Request

def get_store(request: Request):     return request.app.state.store
def get_embedder(request: Request):  return request.app.state.embedder
def get_generator(request: Request): return request.app.state.generator
