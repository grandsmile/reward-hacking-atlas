"""Built-in trajectory adapters and adapter registration."""
from .atif import ATIFAdapter
from .atlas_events import AtlasEventsAdapter
from .generic_json import GenericJSONAdapter
from .registry import get_adapter, list_adapters, register_adapter

register_adapter("atif", ATIFAdapter())
register_adapter("atlas-events", AtlasEventsAdapter())
register_adapter("generic-json", GenericJSONAdapter())

__all__ = ["ATIFAdapter", "AtlasEventsAdapter", "GenericJSONAdapter",
           "get_adapter", "list_adapters", "register_adapter"]
