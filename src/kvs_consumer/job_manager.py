"""Job manager for KVS consumer tasks with FIFO queue and timeout handling."""
import asyncio
import logging
from dataclasses import dataclass

from src.kvs_consumer.config import JOB_TIMEOUT_SECONDS
from src.kvs_consumer.consumer import KvsTranscribeConsumer
from src.kvs_consumer.models import StreamStatusRequest

log = logging.getLogger(__name__)


@dataclass
class Job:
    """Represents a KVS consumer job."""
    contact_id: str
    agent_username: str
    stream_arn: str
    consumer: KvsTranscribeConsumer | None = None


class JobManager:
    """Manages KVS consumer jobs with FIFO queue and timeout handling."""

    def __init__(self):
        self._queue: asyncio.Queue[Job] = asyncio.Queue()
        self._active_jobs: dict[str, asyncio.Task[None]] = {}
        self._worker_task: asyncio.Task[None] | None = None
        self._started: bool = False

    async def start(self):
        """Start the background worker."""
        if self._started:
            return
        self._started = True
        self._worker_task = asyncio.create_task(self._worker_loop())
        log.info("Job manager started")

    async def stop(self):
        """Stop the job manager and cancel all jobs."""
        self._started = False
        
        # Cancel all active jobs
        for contact_id, task in list(self._active_jobs.items()):
            _ = task.cancel()
            log.info("Cancelled job for contact: %s", contact_id)
        
        self._active_jobs.clear()
        
        if self._worker_task:
            _ = self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
        
        log.info("Job manager stopped")

    async def enqueue(self, request: StreamStatusRequest):
        """Add a new job to the queue."""
        # Check if job already exists for this contact
        if request.ContactId in self._active_jobs:
            log.warning("Job already active for contact: %s, ignoring", request.ContactId)
            return
        
        job = Job(contact_id=request.ContactId, agent_username=request.AgentUsername, stream_arn=request.StreamArn)
        await self._queue.put(job)
        log.info("Enqueued job for contact: %s, agent: %s (queue size: %d)", request.ContactId, request.AgentUsername, self._queue.qsize())

    async def cancel(self, contact_id: str):
        """Cancel a running job by contact ID."""
        if contact_id not in self._active_jobs:
            log.warning("No active job found for contact: %s", contact_id)
            return
        
        task = self._active_jobs.pop(contact_id)
        _ = task.cancel()
        log.info("Cancelled job for contact: %s", contact_id)

    def get_active_jobs(self) -> list[str]:
        """Return list of active job contact IDs."""
        return list(self._active_jobs.keys())

    async def _worker_loop(self):
        """Background worker that processes jobs from the queue."""
        log.info("Worker loop started")
        
        while self._started:
            try:
                # Wait for next job with timeout to allow checking _started flag
                try:
                    job = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue
                
                # Skip if job was cancelled before processing
                if job.contact_id in self._active_jobs:
                    log.warning("Job already active for contact: %s, skipping", job.contact_id)
                    continue
                
                # Create and track the job task
                task = asyncio.create_task(self._run_job(job))
                self._active_jobs[job.contact_id] = task
                
            except asyncio.CancelledError:
                break
            except Exception:
                log.exception("Worker loop error")

    async def _run_job(self, job: Job):
        """Run a single KVS consumer job with timeout."""
        log.info("Starting job for contact: %s (timeout: %ds)", job.contact_id, JOB_TIMEOUT_SECONDS)
        
        try:
            # Create consumer
            consumer = KvsTranscribeConsumer(
                stream_arn=job.stream_arn,
                contact_id=job.contact_id,
                agent_username=job.agent_username,
            )
            job.consumer = consumer
            
            # Run consumer in thread pool with timeout
            loop = asyncio.get_event_loop()
            await asyncio.wait_for(
                loop.run_in_executor(None, consumer.run),
                timeout=JOB_TIMEOUT_SECONDS,
            )
            
            log.info("Job completed for contact: %s", job.contact_id)
            
        except asyncio.TimeoutError:
            log.warning("Job timed out for contact: %s (after %ds)", job.contact_id, JOB_TIMEOUT_SECONDS)
            if job.consumer:
                job.consumer.stop()
                
        except asyncio.CancelledError:
            log.info("Job cancelled for contact: %s", job.contact_id)
            if job.consumer:
                job.consumer.stop()
            raise
            
        except Exception:
            log.exception("Job failed for contact: %s", job.contact_id)
            
        finally:
            # Remove from active jobs
            _ = self._active_jobs.pop(job.contact_id, None)


# Global singleton instance
job_manager = JobManager()
