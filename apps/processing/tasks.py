import os
import time
import logging
from django.utils import timezone
from django.conf import settings
from config.celery import app as celery_app
from apps.videos.models import Video, VideoProcessingStatus
from apps.processing.models import ProcessingJob, JobStatus
from apps.detections.models import Detection
from apps.incidents.models import Incident
from apps.evidence.models import EvidenceClip, EvidenceStatus
from services.ai_engine import get_ai_engine_adapter, BoundingBox
from services.risk_scoring import RiskScoringService
from services.evidence import EvidenceClipService

logger = logging.getLogger(__name__)


def execute_video_processing_pipeline(job_id: str):
    """
    Synchronous / Asynchronous core processing pipeline orchestrator.
    Can be run via Celery worker or called synchronously / in background threads.
    """
    try:
        job = ProcessingJob.objects.select_related('video', 'video__exam_hall', 'video__camera').get(id=job_id)
    except ProcessingJob.DoesNotExist:
        logger.error(f"[Pipeline] Job {job_id} not found.")
        return

    video = job.video
    logger.info(f"[Pipeline] Starting AI analytics pipeline for Job {job.id} (Video: {video.original_filename})")

    # Update job & video states to PROCESSING
    job.status = JobStatus.PROCESSING
    job.start_time = timezone.now()
    job.progress_percentage = 5
    job.append_log("Starting AI video intelligence engine...", "INFO")
    job.save(update_fields=['status', 'start_time', 'progress_percentage', 'logs', 'updated_at'])

    video.processing_status = VideoProcessingStatus.PROCESSING
    video.save(update_fields=['processing_status', 'updated_at'])

    try:
        # Progress callback to update database job progress
        def on_progress(pct: int):
            job.progress_percentage = min(95, pct)
            job.append_log(f"Inference progress: {pct}% completed", "DEBUG")
            job.save(update_fields=['progress_percentage', 'logs', 'updated_at'])

        # Instantiate configured AI Engine Adapter
        adapter = get_ai_engine_adapter()
        job.ai_engine_version = getattr(adapter, 'version', 'RF-DETR-SAM2-v2.4.0')
        job.save(update_fields=['ai_engine_version'])

        video_path = video.stored_file.path if video.stored_file else ""
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file missing on offline disk: {video_path}")

        # Execute AI Video Analysis
        start_inference_t = time.time()
        config = job.processing_configuration or {}
        config['video_id'] = str(video.id)

        ai_result = adapter.process_video(
            video_path=video_path,
            config=config,
            progress_callback=on_progress
        )
        inference_time_sec = round(time.time() - start_inference_t, 2)

        job.append_log(f"Inference complete in {inference_time_sec}s. Storing detections...", "INFO")

        # 1. Bulk create Detection instances
        created_detections = []
        detection_objs = []
        for d in ai_result.detections:
            detection_objs.append(
                Detection(
                    video=video,
                    processing_job=job,
                    detection_type=d.detection_type,
                    confidence=d.confidence,
                    timestamp_seconds=d.timestamp_seconds,
                    frame_number=d.frame_number,
                    bounding_box=d.bounding_box.to_dict() if isinstance(d.bounding_box, BoundingBox) else d.bounding_box,
                    tracking_id=d.tracking_id,
                    roi_label=d.roi_label,
                    metadata=d.metadata,
                )
            )

        if detection_objs:
            created_detections = Detection.objects.bulk_create(detection_objs)
            job.append_log(f"Successfully recorded {len(created_detections)} AI frame detections.", "INFO")

        # 2. Risk Scoring & Incident Synthesis
        risk_service = RiskScoringService(config=config)
        incidents_created_count = 0

        for inc_candidate in ai_result.incidents:
            duration = max(1.0, inc_candidate.end_timestamp - inc_candidate.start_timestamp)
            num_related = len(inc_candidate.related_detection_indices) or 1

            # Algorithmic risk score calculation
            calculated_risk, calculated_severity = risk_service.calculate_risk(
                incident_type=inc_candidate.incident_type,
                confidence=inc_candidate.confidence,
                duration=duration,
                detection_count=num_related,
            )

            # Allow explicit override from candidate if provided
            final_risk = inc_candidate.risk_score if inc_candidate.risk_score is not None else calculated_risk
            final_sev = risk_service.classify_severity(final_risk)

            incident = Incident.objects.create(
                video=video,
                processing_job=job,
                exam_hall=video.exam_hall,
                camera=video.camera,
                incident_type=inc_candidate.incident_type,
                severity=final_sev,
                risk_score=final_risk,
                start_timestamp=inc_candidate.start_timestamp,
                end_timestamp=inc_candidate.end_timestamp,
                duration=duration,
                confidence=inc_candidate.confidence,
                description=inc_candidate.description,
                metadata=inc_candidate.metadata,
            )
            incidents_created_count += 1

            # Attach related detections
            matched_detections = []
            for idx in inc_candidate.related_detection_indices:
                if 0 <= idx < len(created_detections):
                    matched_detections.append(created_detections[idx])

            if matched_detections:
                incident.related_detections.set(matched_detections)
                incident.primary_detection = matched_detections[0]
                incident.save(update_fields=['primary_detection'])

            # 3. Generate Evidence Clip for high/critical incidents or upon request
            if final_risk >= 35 or final_sev in ['MEDIUM', 'HIGH', 'CRITICAL']:
                clip_filename = f"evidence_{incident.id}.mp4"
                rel_clip_path = os.path.join('evidence_clips', str(incident.id), clip_filename)
                abs_clip_path = os.path.join(settings.MEDIA_ROOT, rel_clip_path)

                clip_success, clip_err = EvidenceClipService.generate_clip(
                    source_video_path=video_path,
                    output_clip_path=abs_clip_path,
                    start_seconds=incident.start_timestamp,
                    end_seconds=incident.end_timestamp,
                )

                EvidenceClip.objects.create(
                    incident=incident,
                    video=video,
                    start_time=max(0.0, incident.start_timestamp - 3.0),
                    end_time=incident.end_timestamp + 3.0,
                    duration=duration + 6.0,
                    clip_file=rel_clip_path if clip_success else None,
                    file_size=os.path.getsize(abs_clip_path) if (clip_success and os.path.exists(abs_clip_path)) else 0,
                    status=EvidenceStatus.COMPLETED if clip_success else EvidenceStatus.FAILED,
                    error_message=clip_err or '',
                )

        # Update Job Metrics & Status to COMPLETED
        job.status = JobStatus.COMPLETED
        job.progress_percentage = 100
        job.end_time = timezone.now()
        job.execution_metrics = {
            'inference_time_seconds': inference_time_sec,
            'detections_count': len(created_detections),
            'incidents_count': incidents_created_count,
            'ai_engine_result_status': ai_result.status,
        }
        job.append_log(
            f"Pipeline finished successfully. {incidents_created_count} suspicious incidents logged.", "INFO"
        )
        job.save(update_fields=['status', 'progress_percentage', 'end_time', 'execution_metrics', 'logs', 'updated_at'])

        video.processing_status = VideoProcessingStatus.COMPLETED
        video.save(update_fields=['processing_status', 'updated_at'])

        logger.info(f"[Pipeline] Job {job.id} completed successfully.")

    except Exception as e:
        logger.exception(f"[Pipeline] Job {job.id} failed with error: {e}")
        job.status = JobStatus.FAILED
        job.error_message = str(e)
        job.end_time = timezone.now()
        job.append_log(f"Pipeline error: {str(e)}", "ERROR")
        job.save(update_fields=['status', 'error_message', 'end_time', 'logs', 'updated_at'])

        video.processing_status = VideoProcessingStatus.FAILED
        video.save(update_fields=['processing_status', 'updated_at'])


# Celery Task Definition
@celery_app.task(bind=True, name='apps.processing.tasks.process_video_job_task')
def process_video_job_task(self, job_id: str):
    """Celery background task entrypoint."""
    execute_video_processing_pipeline(job_id)


def trigger_processing_job(job_id: str):
    """
    Dispatches processing job.
    If CELERY_ALWAYS_EAGER is True (or in unit tests), executes synchronously.
    Otherwise dispatches via Celery worker with fallback to daemon thread.
    """
    is_eager = getattr(settings, 'CELERY_ALWAYS_EAGER', False)
    if is_eager:
        execute_video_processing_pipeline(job_id)
        return

    try:
        process_video_job_task.delay(job_id)
        return
    except Exception as e:
        logger.warning(f"Celery task dispatch failed ({e}), falling back to background thread executor.")

    # Standalone Thread Fallback
    import threading
    thread = threading.Thread(target=execute_video_processing_pipeline, args=(job_id,), daemon=True)
    thread.start()
