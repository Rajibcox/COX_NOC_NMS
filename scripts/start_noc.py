#!/usr/bin/env python3
"""
Network NOC Platform - Startup Script
This script starts the NOC platform with proper initialization.
"""

import os
import sys
import asyncio
import signal
import logging
from pathlib import Path

# Add project root to Python path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.config import get_project_root, validate_startup, get_data_dir, get_logs_dir
from core.logging import setup_logging, get_organization_logger, set_log_dir
from core.logging import setup_logging, get_organization_logger

# Configure logging - MUST be done before any other logging calls
from core.logging import setup_logging
setup_logging(Path('./logs'))

logger = logging.getLogger(__name__)


class NOCApplication:
    """Main NOC Application class."""
    
    def __init__(self):
        self.project_root = get_project_root()
        self.data_dir = get_data_dir()
        self.logs_dir = get_logs_dir()
        self._running = False
        self._tasks = []
        
    async def initialize(self) -> bool:
        """Initialize the application."""
        logger.info(f"Starting Network NOC Platform...")
        logger.info(f"Project root: {self.project_root}")
        logger.info(f"Data directory: {self.data_dir}")
        logger.info(f"Logs directory: {self.logs_dir}")
        
        # Validate startup
        warnings = validate_startup()
        if warnings:
            for warning in warnings:
                logger.warning(f"Startup warning: {warning}")
        
        # Set up logging directory
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        set_log_dir(self.logs_dir)
        
        # Load environment
        from core.config import load_env
        load_env()
        
        logger.info("Initialization complete")
        return True
    
    async def start(self) -> None:
        """Start the application services."""
        self._running = True
        logger.info("Starting NOC services...")
        
        # Start monitoring engine
        # await self._start_monitoring()
        
        # Start web server
        # await self._start_web_server()
        
        logger.info("All services started")
    
    async def stop(self) -> None:
        """Stop the application gracefully."""
        logger.info("Stopping NOC services...")
        self._running = False
        
        # Cancel all tasks
        for task in self._tasks:
            task.cancel()
        
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        
        logger.info("All services stopped")
    
    def setup_signal_handlers(self) -> None:
        """Set up signal handlers for graceful shutdown."""
        loop = asyncio.get_event_loop()
        
        def signal_handler(sig, frame):
            logger.info(f"Received signal {sig}, shutting down...")
            asyncio.create_task(self.stop())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def run(self) -> None:
        """Main run loop."""
        if not await self.initialize():
            logger.error("Initialization failed")
            return
        
        self.setup_signal_handlers()
        await self.start()
        
        # Keep running until stopped
        try:
            while self._running:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            pass
        finally:
            await self.stop()


async def main():
    """Main entry point."""
    app = NOCApplication()
    await app.run()


if __name__ == "__main__":
    asyncio.run(main())
