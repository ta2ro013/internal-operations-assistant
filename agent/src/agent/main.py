import os

from agent.app import create_app
from agent.assistant import create_agent
from agent.backoffice import Backoffice
from agent.filing.config import create_filer
from agent.llm import create_chat_client
from agent.tools import create_tools

backoffice = Backoffice(os.environ["BACKOFFICE_URL"])
tools = create_tools(backoffice, create_filer(os.environ, backoffice))
app = create_app(create_agent(create_chat_client(os.environ), tools))
