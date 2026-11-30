interface DurableObjectId {}

interface DurableObjectNamespace {
  idFromName(name: string): DurableObjectId;
  get(id: DurableObjectId): {
    fetch(request: Request): Promise<Response>;
  };
}

interface DurableObjectState {
  id: DurableObjectId;
  storage: unknown;
}
