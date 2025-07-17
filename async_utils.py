#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Async Utilities for MyAnimeList Dashboard
Provides async/await pattern utilities for better performance.
"""

import asyncio
import aiohttp
import json
import time
from typing import List, Dict, Any, Optional, Callable
from concurrent.futures import ThreadPoolExecutor
import threading

class AsyncRequestManager:
    """Manages async HTTP requests with connection pooling and retries."""
    
    def __init__(self, max_connections=20, timeout=15, max_retries=3):
        """
        Initialize async request manager.
        
        Args:
            max_connections (int): Maximum concurrent connections
            timeout (int): Request timeout in seconds
            max_retries (int): Maximum retry attempts
        """
        self.max_connections = max_connections
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.max_retries = max_retries
        self.session = None
        self.lock = asyncio.Lock() if asyncio.get_event_loop().is_running() else threading.Lock()
    
    async def get_session(self):
        """Get or create aiohttp session."""
        if self.session is None or self.session.closed:
            connector = aiohttp.TCPConnector(
                limit=self.max_connections,
                limit_per_host=10,
                ttl_dns_cache=300,
                use_dns_cache=True,
            )
            self.session = aiohttp.ClientSession(
                connector=connector,
                timeout=self.timeout
            )
        return self.session
    
    async def close(self):
        """Close the session."""
        if self.session and not self.session.closed:
            await self.session.close()
    
    async def make_request(self, url: str, method: str = 'GET', 
                          headers: Optional[Dict] = None, 
                          params: Optional[Dict] = None,
                          data: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Make an async HTTP request with retries.
        
        Args:
            url (str): Request URL
            method (str): HTTP method
            headers (dict, optional): Request headers
            params (dict, optional): URL parameters
            data (dict, optional): Request data
            
        Returns:
            Dict containing response data and metadata
        """
        session = await self.get_session()
        
        for attempt in range(self.max_retries + 1):
            try:
                start_time = time.time()
                
                async with session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    data=data
                ) as response:
                    duration = time.time() - start_time
                    
                    if response.status == 200:
                        content = await response.json()
                        return {
                            'success': True,
                            'data': content,
                            'status_code': response.status,
                            'duration': duration,
                            'attempt': attempt + 1
                        }
                    else:
                        # For non-200 status codes, still return the response
                        try:
                            content = await response.json()
                        except:
                            content = await response.text()
                        
                        return {
                            'success': False,
                            'data': content,
                            'status_code': response.status,
                            'duration': duration,
                            'attempt': attempt + 1
                        }
            
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                if attempt == self.max_retries:
                    return {
                        'success': False,
                        'error': str(e),
                        'status_code': 0,
                        'duration': time.time() - start_time,
                        'attempt': attempt + 1
                    }
                
                # Exponential backoff
                await asyncio.sleep(2 ** attempt)
    
    async def make_batch_requests(self, requests: List[Dict[str, Any]], 
                                 max_concurrent: int = 10) -> List[Dict[str, Any]]:
        """
        Make multiple async requests concurrently.
        
        Args:
            requests (list): List of request dictionaries
            max_concurrent (int): Maximum concurrent requests
            
        Returns:
            List of response dictionaries
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def bounded_request(request_data):
            async with semaphore:
                return await self.make_request(**request_data)
        
        tasks = [bounded_request(req) for req in requests]
        return await asyncio.gather(*tasks, return_exceptions=True)

class SearchDebouncer:
    """Debounces search requests to prevent excessive API calls."""
    
    def __init__(self, delay: float = 0.5):
        """
        Initialize debouncer.
        
        Args:
            delay (float): Debounce delay in seconds
        """
        self.delay = delay
        self.pending_tasks = {}
        self.lock = threading.RLock()
    
    def debounce(self, key: str, func: Callable, *args, **kwargs):
        """
        Debounce a function call.
        
        Args:
            key (str): Unique key for the operation
            func (callable): Function to call
            *args, **kwargs: Function arguments
            
        Returns:
            Future that will contain the result
        """
        with self.lock:
            # Cancel existing task for this key
            if key in self.pending_tasks:
                self.pending_tasks[key].cancel()
            
            # Create new task
            async def delayed_call():
                await asyncio.sleep(self.delay)
                with self.lock:
                    if key in self.pending_tasks:
                        del self.pending_tasks[key]
                return func(*args, **kwargs)
            
            # Store and return the task
            task = asyncio.create_task(delayed_call())
            self.pending_tasks[key] = task
            return task

class BackgroundTaskManager:
    """Manages background tasks for data refresh and maintenance."""
    
    def __init__(self):
        """Initialize background task manager."""
        self.tasks = {}
        self.running = False
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    def start(self):
        """Start background task management."""
        self.running = True
    
    def stop(self):
        """Stop all background tasks."""
        self.running = False
        for task in self.tasks.values():
            task.cancel()
        self.tasks.clear()
        self.executor.shutdown(wait=True)
    
    def schedule_task(self, name: str, func: Callable, interval: float, 
                     delay: float = 0, *args, **kwargs):
        """
        Schedule a recurring background task.
        
        Args:
            name (str): Task name
            func (callable): Function to execute
            interval (float): Interval between executions (seconds)
            delay (float): Initial delay before first execution
            *args, **kwargs: Function arguments
        """
        async def task_runner():
            if delay > 0:
                await asyncio.sleep(delay)
            
            while self.running:
                try:
                    # Run function in thread pool if it's not async
                    if asyncio.iscoroutinefunction(func):
                        await func(*args, **kwargs)
                    else:
                        loop = asyncio.get_event_loop()
                        await loop.run_in_executor(self.executor, func, *args, **kwargs)
                    
                    await asyncio.sleep(interval)
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    print(f"Background task {name} error: {e}")
                    # Continue running despite errors
                    await asyncio.sleep(interval)
        
        if name in self.tasks:
            self.tasks[name].cancel()
        
        self.tasks[name] = asyncio.create_task(task_runner())
    
    def cancel_task(self, name: str):
        """Cancel a specific background task."""
        if name in self.tasks:
            self.tasks[name].cancel()
            del self.tasks[name]

class LazyLoader:
    """Implements lazy loading for images and data."""
    
    def __init__(self, batch_size: int = 10):
        """
        Initialize lazy loader.
        
        Args:
            batch_size (int): Number of items to load in each batch
        """
        self.batch_size = batch_size
        self.loaded_items = set()
        self.pending_items = set()
    
    def should_load(self, item_id: str, viewport_position: int, 
                   item_position: int, buffer: int = 5) -> bool:
        """
        Determine if an item should be loaded based on viewport position.
        
        Args:
            item_id (str): Unique item identifier
            viewport_position (int): Current viewport position
            item_position (int): Item position in list
            buffer (int): Number of items to preload outside viewport
            
        Returns:
            bool: Whether item should be loaded
        """
        if item_id in self.loaded_items or item_id in self.pending_items:
            return False
        
        # Load if item is within viewport + buffer
        return abs(item_position - viewport_position) <= buffer
    
    def mark_loading(self, item_id: str):
        """Mark an item as currently loading."""
        self.pending_items.add(item_id)
    
    def mark_loaded(self, item_id: str):
        """Mark an item as loaded."""
        self.pending_items.discard(item_id)
        self.loaded_items.add(item_id)
    
    def get_batch_to_load(self, item_ids: List[str], viewport_position: int, 
                         buffer: int = 5) -> List[str]:
        """
        Get a batch of items that should be loaded.
        
        Args:
            item_ids (list): List of all item IDs
            viewport_position (int): Current viewport position
            buffer (int): Loading buffer size
            
        Returns:
            List of item IDs to load
        """
        to_load = []
        
        for i, item_id in enumerate(item_ids):
            if (len(to_load) >= self.batch_size or
                not self.should_load(item_id, viewport_position, i, buffer)):
                continue
            
            to_load.append(item_id)
            self.mark_loading(item_id)
        
        return to_load

# Global instances
async_request_manager = AsyncRequestManager()
search_debouncer = SearchDebouncer()
background_task_manager = BackgroundTaskManager()
lazy_loader = LazyLoader()
