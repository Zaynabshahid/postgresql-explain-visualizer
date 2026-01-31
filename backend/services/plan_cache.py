# backend/services/plan_cache.py
"""
Plan Caching & TTL: In-memory cache with configurable TTL and LRU eviction.
Provides fast access to frequently used plans with automatic expiration.
"""

from typing import Dict, Any, Optional, List, Callable
from datetime import datetime, timedelta
from collections import OrderedDict
import threading
import time
import hashlib
import json


class CacheEntry:
    """Represents a single cache entry with TTL tracking."""
    
    def __init__(
        self,
        key: str,
        value: Any,
        ttl_seconds: int,
        created_at: Optional[datetime] = None
    ):
        self.key = key
        self.value = value
        self.ttl_seconds = ttl_seconds
        self.created_at = created_at or datetime.utcnow()
        self.last_accessed = self.created_at
        self.access_count = 0
    
    @property
    def expires_at(self) -> datetime:
        """Get expiration time."""
        return self.created_at + timedelta(seconds=self.ttl_seconds)
    
    @property
    def is_expired(self) -> bool:
        """Check if entry has expired."""
        return datetime.utcnow() > self.expires_at
    
    @property
    def remaining_ttl(self) -> float:
        """Get remaining TTL in seconds."""
        remaining = (self.expires_at - datetime.utcnow()).total_seconds()
        return max(0, remaining)
    
    def touch(self):
        """Update last access time and count."""
        self.last_accessed = datetime.utcnow()
        self.access_count += 1


class PlanCache:
    """
    LRU cache for execution plans with TTL support.
    Thread-safe implementation with configurable size and expiration.
    """
    
    def __init__(
        self,
        max_size: int = 1000,
        default_ttl: int = 3600,  # 1 hour default
        cleanup_interval: int = 60  # Cleanup every 60 seconds
    ):
        """
        Initialize the plan cache.
        
        Args:
            max_size: Maximum number of entries
            default_ttl: Default TTL in seconds
            cleanup_interval: Interval for automatic cleanup
        """
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cleanup_interval = cleanup_interval
        
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.RLock()
        self._invalidation_hooks: List[Callable[[str], None]] = []
        
        # Statistics
        self._hits = 0
        self._misses = 0
        self._evictions = 0
        
        # Start background cleanup thread
        self._cleanup_thread: Optional[threading.Thread] = None
        self._stop_cleanup = threading.Event()
        self._start_cleanup_thread()
    
    def _start_cleanup_thread(self):
        """Start the background cleanup thread."""
        if self._cleanup_thread is None or not self._cleanup_thread.is_alive():
            self._stop_cleanup.clear()
            self._cleanup_thread = threading.Thread(
                target=self._cleanup_loop,
                daemon=True
            )
            self._cleanup_thread.start()
    
    def _cleanup_loop(self):
        """Background loop for cleaning expired entries."""
        while not self._stop_cleanup.wait(self.cleanup_interval):
            self.cleanup_expired()
    
    def stop(self):
        """Stop the background cleanup thread."""
        self._stop_cleanup.set()
        if self._cleanup_thread:
            self._cleanup_thread.join(timeout=5)
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get a value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        with self._lock:
            entry = self._cache.get(key)
            
            if entry is None:
                self._misses += 1
                return None
            
            if entry.is_expired:
                self._remove(key)
                self._misses += 1
                return None
            
            # Move to end (most recently used)
            self._cache.move_to_end(key)
            entry.touch()
            self._hits += 1
            
            return entry.value
    
    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> CacheEntry:
        """
        Set a value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: TTL in seconds (uses default if None)
            
        Returns:
            The created cache entry
        """
        ttl = ttl or self.default_ttl
        
        with self._lock:
            # Remove if exists
            if key in self._cache:
                del self._cache[key]
            
            # Evict if at capacity
            while len(self._cache) >= self.max_size:
                self._evict_oldest()
            
            entry = CacheEntry(key, value, ttl)
            self._cache[key] = entry
            
            return entry
    
    def delete(self, key: str) -> bool:
        """
        Delete a key from cache.
        
        Args:
            key: Cache key to delete
            
        Returns:
            True if key was deleted
        """
        with self._lock:
            return self._remove(key)
    
    def _remove(self, key: str) -> bool:
        """Internal remove with hook notifications."""
        if key in self._cache:
            del self._cache[key]
            # Notify invalidation hooks
            for hook in self._invalidation_hooks:
                try:
                    hook(key)
                except Exception:
                    pass
            return True
        return False
    
    def _evict_oldest(self):
        """Evict the oldest (least recently used) entry."""
        if self._cache:
            oldest_key = next(iter(self._cache))
            self._remove(oldest_key)
            self._evictions += 1
    
    def exists(self, key: str) -> bool:
        """Check if a key exists and is not expired."""
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return False
            if entry.is_expired:
                self._remove(key)
                return False
            return True
    
    def get_or_set(
        self,
        key: str,
        factory: Callable[[], Any],
        ttl: Optional[int] = None
    ) -> Any:
        """
        Get value or compute and set if missing.
        
        Args:
            key: Cache key
            factory: Function to compute value if missing
            ttl: TTL in seconds
            
        Returns:
            Cached or computed value
        """
        value = self.get(key)
        if value is not None:
            return value
        
        value = factory()
        self.set(key, value, ttl)
        return value
    
    def invalidate_pattern(self, pattern: str):
        """
        Invalidate all keys matching a pattern.
        
        Args:
            pattern: Pattern to match (supports * wildcard)
        """
        import fnmatch
        
        with self._lock:
            keys_to_remove = [
                key for key in self._cache.keys()
                if fnmatch.fnmatch(key, pattern)
            ]
            for key in keys_to_remove:
                self._remove(key)
    
    def cleanup_expired(self) -> int:
        """
        Remove all expired entries.
        
        Returns:
            Number of entries removed
        """
        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if entry.is_expired
            ]
            for key in expired_keys:
                self._remove(key)
            return len(expired_keys)
    
    def clear(self):
        """Clear all cache entries."""
        with self._lock:
            self._cache.clear()
            self._hits = 0
            self._misses = 0
            self._evictions = 0
    
    def add_invalidation_hook(self, hook: Callable[[str], None]):
        """
        Add a hook to be called when entries are invalidated.
        
        Args:
            hook: Function taking the invalidated key
        """
        self._invalidation_hooks.append(hook)
    
    def remove_invalidation_hook(self, hook: Callable[[str], None]):
        """Remove an invalidation hook."""
        if hook in self._invalidation_hooks:
            self._invalidation_hooks.remove(hook)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_requests = self._hits + self._misses
            hit_rate = (self._hits / total_requests * 100) if total_requests > 0 else 0
            
            # Calculate memory usage estimate
            total_entries = len(self._cache)
            
            return {
                "total_entries": total_entries,
                "max_size": self.max_size,
                "utilization": (total_entries / self.max_size * 100) if self.max_size > 0 else 0,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": round(hit_rate, 2),
                "evictions": self._evictions,
                "default_ttl": self.default_ttl
            }
    
    def get_entry_info(self, key: str) -> Optional[Dict[str, Any]]:
        """Get detailed info about a cache entry."""
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            
            return {
                "key": entry.key,
                "created_at": entry.created_at.isoformat(),
                "last_accessed": entry.last_accessed.isoformat(),
                "expires_at": entry.expires_at.isoformat(),
                "remaining_ttl": entry.remaining_ttl,
                "access_count": entry.access_count,
                "is_expired": entry.is_expired
            }
    
    def list_keys(self, pattern: Optional[str] = None) -> List[str]:
        """
        List all cache keys, optionally filtered by pattern.
        
        Args:
            pattern: Optional glob pattern to filter keys
            
        Returns:
            List of matching keys
        """
        import fnmatch
        
        with self._lock:
            keys = list(self._cache.keys())
            if pattern:
                keys = [k for k in keys if fnmatch.fnmatch(k, pattern)]
            return keys


class PlanCacheKeyBuilder:
    """Helper for building consistent cache keys."""
    
    @staticmethod
    def plan_key(plan_id: str) -> str:
        """Key for a plan by ID."""
        return f"plan:{plan_id}"
    
    @staticmethod
    def fingerprint_key(fingerprint: str) -> str:
        """Key for plans by fingerprint."""
        return f"fingerprint:{fingerprint}"
    
    @staticmethod
    def query_key(query_hash: str) -> str:
        """Key for plans by query hash."""
        return f"query:{query_hash}"
    
    @staticmethod
    def server_key(server_id: str) -> str:
        """Key for plans by server."""
        return f"server:{server_id}"
    
    @staticmethod
    def explain_result_key(query: str, server_id: str) -> str:
        """Key for explain results."""
        query_hash = hashlib.md5(query.encode()).hexdigest()
        return f"explain:{server_id}:{query_hash}"


# Global instance
plan_cache = PlanCache()
key_builder = PlanCacheKeyBuilder()
