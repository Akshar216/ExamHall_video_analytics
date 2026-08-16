import os
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from django.conf import settings
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.videos.models import ExamHall, Camera, Video, VideoProcessingStatus
from apps.processing.models import ProcessingJob, JobStatus
from apps.detections.models import Detection, DetectionType
from apps.incidents.models import Incident, IncidentType, IncidentSeverity, IncidentStatus
from apps.evidence.models import EvidenceClip, EvidenceStatus
from apps.reports.models import IncidentReport, ReportFormat, ReportStatus
from apps.datasets.models import Dataset, DatasetType, AnnotationFormat
from services.report_generation import ReportGeneratorService


class Command(BaseCommand):
    help = "Seeds database with rich realistic examination analytics demo data for hackathon presentation."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("==> Seeding Offline Exam Hall Analytics Demo Data..."))

        # 1. Create Users
        admin_user, _ = User.objects.get_or_create(
            email='admin@examshield.local',
            defaults={
                'username': 'admin',
                'first_name': 'Chief Admin',
                'last_name': 'Officer',
                'role': UserRole.ADMIN,
                'badge_number': 'ADM-001',
                'department': 'Examination Integrity Division',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        admin_user.set_password('Admin@123')
        admin_user.save()

        investigator_user, _ = User.objects.get_or_create(
            email='investigator@examshield.local',
            defaults={
                'username': 'investigator',
                'first_name': 'Sarah',
                'last_name': 'Jenkins',
                'role': UserRole.INVESTIGATOR,
                'badge_number': 'INV-402',
                'department': 'Forensic Academic Auditing',
            }
        )
        investigator_user.set_password('Investigator@123')
        investigator_user.save()

        operator_user, _ = User.objects.get_or_create(
            email='operator@examshield.local',
            defaults={
                'username': 'operator',
                'first_name': 'Michael',
                'last_name': 'Chen',
                'role': UserRole.OPERATOR,
                'badge_number': 'OP-108',
                'department': 'CCTV Surveillance Operations',
            }
        )
        operator_user.set_password('Operator@123')
        operator_user.save()

        self.stdout.write(self.style.SUCCESS("[OK] Demo users created (admin, investigator, operator)"))

        # 2. Create Exam Halls
        hall_a, _ = ExamHall.objects.get_or_create(
            code='HALL-A101',
            defaults={
                'name': 'Main Auditorium Examination Hall',
                'building': 'Science & Technology Complex',
                'floor': 1,
                'capacity': 120,
            }
        )

        hall_b, _ = ExamHall.objects.get_or_create(
            code='HALL-B204',
            defaults={
                'name': 'Engineering Wing Exam Hall B',
                'building': 'Engineering Center',
                'floor': 2,
                'capacity': 80,
            }
        )

        # 3. Create Cameras
        cam_1, _ = Camera.objects.get_or_create(
            camera_code='CAM-AUD-01',
            defaults={
                'exam_hall': hall_a,
                'name': 'Auditorium Front Panoramic View',
                'location_description': 'Mounted front center above proctor stage overlooking Rows A-H',
                'resolution': '1920x1080',
                'fps': 30.0,
            }
        )

        cam_2, _ = Camera.objects.get_or_create(
            camera_code='CAM-AUD-02',
            defaults={
                'exam_hall': hall_a,
                'name': 'Auditorium Rear Left Angle',
                'location_description': 'Rear elevated angle covering Left Wing Seats B1-B8',
                'resolution': '1920x1080',
                'fps': 30.0,
            }
        )

        cam_3, _ = Camera.objects.get_or_create(
            camera_code='CAM-ENG-01',
            defaults={
                'exam_hall': hall_b,
                'name': 'Engineering Hall B Overhead',
                'location_description': 'Ceiling mounted center view',
                'resolution': '1920x1080',
                'fps': 30.0,
            }
        )

        self.stdout.write(self.style.SUCCESS("[OK] Exam halls and CCTV cameras registered"))

        # 4. Create Video Record with sample file
        dummy_video_content = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00isommp42\x00\x00\x00\x08free" + (b"\x00" * 1024 * 100)
        
        video_1, _ = Video.objects.get_or_create(
            original_filename='cctv_auditorium_math_exam_20260816.mp4',
            defaults={
                'file_size': len(dummy_video_content),
                'file_type': 'video/mp4',
                'duration': 180.0,
                'resolution': '1920x1080',
                'fps': 30.0,
                'total_frames': 5400,
                'camera': cam_1,
                'exam_hall': hall_a,
                'uploaded_by': operator_user,
                'processing_status': VideoProcessingStatus.COMPLETED,
                'metadata': {
                    'exam_subject': 'Advanced Applied Mathematics',
                    'session_id': 'EXAM-2026-MATH-01',
                    'invigilators_present': ['Dr. Robert Smith', 'Prof. Angela Davis'],
                }
            }
        )
        if not video_1.stored_file:
            video_1.stored_file.save('cctv_auditorium_math_exam_20260816.mp4', ContentFile(dummy_video_content))
            video_1.save()

        # 5. Create Completed Processing Job
        job_1, _ = ProcessingJob.objects.get_or_create(
            video=video_1,
            defaults={
                'requested_by': operator_user,
                'status': JobStatus.COMPLETED,
                'start_time': timezone.now() - timezone.timedelta(minutes=15),
                'end_time': timezone.now() - timezone.timedelta(minutes=12),
                'progress_percentage': 100,
                'ai_engine_version': 'RF-DETR-SAM2-v2.4.0',
                'processing_configuration': {
                    'detection_types': ['PERSON', 'MOBILE_PHONE', 'UNAUTHORIZED_OBJECT', 'ABNORMAL_MOVEMENT', 'SUSPICIOUS_INTERACTION'],
                    'confidence_threshold': 0.60,
                    'risk_sensitivity': 'STANDARD',
                },
                'execution_metrics': {
                    'inference_time_seconds': 14.8,
                    'fps_throughput': 364.8,
                    'total_frames_analyzed': 5400,
                },
                'logs': [
                    {'timestamp': timezone.now().isoformat(), 'level': 'INFO', 'message': 'Job submitted by operator.'},
                    {'timestamp': timezone.now().isoformat(), 'level': 'INFO', 'message': 'RF-DETR model loaded.'},
                    {'timestamp': timezone.now().isoformat(), 'level': 'INFO', 'message': 'SAM2 segmentation engine engaged.'},
                    {'timestamp': timezone.now().isoformat(), 'level': 'INFO', 'message': 'Analysis complete. 4 incidents flagged.'},
                ]
            }
        )

        # 6. Create Realistic Detections
        # Mobile phone detections at Seat B4
        d1 = Detection.objects.create(
            video=video_1,
            processing_job=job_1,
            detection_type=DetectionType.MOBILE_PHONE,
            confidence=0.954,
            timestamp_seconds=14.2,
            frame_number=426,
            bounding_box={'x': 915.0, 'y': 520.0, 'width': 45.0, 'height': 75.0},
            tracking_id='TRK-OBJ-01',
            roi_label='Seat B4',
            metadata={'screen_glow_detected': True, 'device_orientation': 'vertical_handheld'},
        )
        d2 = Detection.objects.create(
            video=video_1,
            processing_job=job_1,
            detection_type=DetectionType.MOBILE_PHONE,
            confidence=0.942,
            timestamp_seconds=18.5,
            frame_number=555,
            bounding_box={'x': 918.0, 'y': 522.0, 'width': 44.0, 'height': 74.0},
            tracking_id='TRK-OBJ-01',
            roi_label='Seat B4',
            metadata={'screen_glow_detected': True},
        )

        # Unauthorized formula notes at Seat C2
        d3 = Detection.objects.create(
            video=video_1,
            processing_job=job_1,
            detection_type=DetectionType.UNAUTHORIZED_OBJECT,
            confidence=0.887,
            timestamp_seconds=34.0,
            frame_number=1020,
            bounding_box={'x': 435.0, 'y': 740.0, 'width': 55.0, 'height': 40.0},
            tracking_id='TRK-OBJ-02',
            roi_label='Seat C2',
            metadata={'object_classification': 'cheat_sheet_slip'},
        )

        # Abnormal head turn at Seat A3
        d4 = Detection.objects.create(
            video=video_1,
            processing_job=job_1,
            detection_type=DetectionType.ABNORMAL_MOVEMENT,
            confidence=0.841,
            timestamp_seconds=61.0,
            frame_number=1830,
            bounding_box={'x': 620.0, 'y': 170.0, 'width': 130.0, 'height': 170.0},
            tracking_id='TRK-P03',
            roi_label='Seat A3',
            metadata={'head_pose_yaw': 68.5, 'peeking_duration_seconds': 14.0},
        )

        # 7. Create Incidents with Risk Scores
        # Incident 1: Mobile Phone (Critical Risk: 92)
        inc_1 = Incident.objects.create(
            video=video_1,
            processing_job=job_1,
            exam_hall=hall_a,
            camera=cam_1,
            incident_type=IncidentType.MOBILE_PHONE,
            severity=IncidentSeverity.CRITICAL,
            risk_score=92,
            start_timestamp=12.5,
            end_timestamp=24.8,
            duration=12.3,
            confidence=0.95,
            description="Candidate at Seat B4 concealed and operated a mobile smartphone under the desk while proctor patrolled opposite row.",
            status=IncidentStatus.CONFIRMED,
            reviewer_notes="Investigator confirmed smartphone screen illumination on video evidence. Candidate called for disciplinary hearing.",
            reviewed_by=investigator_user,
            reviewed_at=timezone.now() - timezone.timedelta(minutes=5),
            primary_detection=d1,
            metadata={'target_seat': 'Seat B4', 'candidate_id': 'STU-2026-8941'},
        )
        inc_1.related_detections.set([d1, d2])

        # Create Evidence Clip for Incident 1
        clip_rel = f"evidence_clips/{inc_1.id}/evidence_{inc_1.id}.mp4"
        clip_abs = os.path.join(settings.MEDIA_ROOT, clip_rel)
        os.makedirs(os.path.dirname(clip_abs), exist_ok=True)
        with open(clip_abs, 'wb') as f:
            f.write(dummy_video_content)

        EvidenceClip.objects.create(
            incident=inc_1,
            video=video_1,
            start_time=9.5,
            end_time=27.8,
            duration=18.3,
            clip_file=clip_rel,
            file_size=len(dummy_video_content),
            status=EvidenceStatus.COMPLETED,
        )

        # Incident 2: Unauthorized notes (High Risk: 78)
        inc_2 = Incident.objects.create(
            video=video_1,
            processing_job=job_1,
            exam_hall=hall_a,
            camera=cam_1,
            incident_type=IncidentType.UNAUTHORIZED_OBJECT,
            severity=IncidentSeverity.HIGH,
            risk_score=78,
            start_timestamp=32.0,
            end_timestamp=44.5,
            duration=12.5,
            confidence=0.89,
            description="Unauthorized printed formula notes detected beneath the answer booklet at Seat C2.",
            status=IncidentStatus.REVIEWING,
            primary_detection=d3,
            metadata={'target_seat': 'Seat C2', 'candidate_id': 'STU-2026-4412'},
        )
        inc_2.related_detections.set([d3])

        # Incident 3: Peeking (Medium Risk: 48)
        inc_3 = Incident.objects.create(
            video=video_1,
            processing_job=job_1,
            exam_hall=hall_a,
            camera=cam_1,
            incident_type=IncidentType.ABNORMAL_MOVEMENT,
            severity=IncidentSeverity.MEDIUM,
            risk_score=48,
            start_timestamp=58.0,
            end_timestamp=72.0,
            duration=14.0,
            confidence=0.85,
            description="Repeated abnormal head rotation (>65°) towards adjacent candidate at Seat A2.",
            status=IncidentStatus.NEW,
            primary_detection=d4,
            metadata={'target_seat': 'Seat A3', 'neighbor_target': 'Seat A2'},
        )
        inc_3.related_detections.set([d4])

        self.stdout.write(self.style.SUCCESS("[OK] Realistic detections, incidents, and evidence clips generated"))

        # 8. Create Benchmark Dataset
        dummy_dataset_content = b'{"info": {"description": "Offline Exam Hall Benchmark Dataset v1.0"}}'
        dataset_1, _ = Dataset.objects.get_or_create(
            code='DS-EXAM-BENCH-2026',
            defaults={
                'name': 'National Examination CCTV Irregularity Benchmark',
                'description': 'Curated spatial-temporal benchmark dataset containing 1,200 annotated frames of mobile phone concealment, unauthorized notes, and peeking postures.',
                'version': 'v1.2.0',
                'dataset_type': DatasetType.BENCHMARK,
                'annotation_format': AnnotationFormat.COCO,
                'file_size': len(dummy_dataset_content),
                'sample_count': 1200,
                'created_by': admin_user,
                'metadata': {
                    'classes': ['person', 'mobile_phone', 'cheat_sheet', 'smartwatch', 'interaction_event'],
                    'resolution': '1920x1080',
                    'fps': 30,
                }
            }
        )
        if not dataset_1.file:
            dataset_1.file.save('dataset_benchmark_v1.2.json', ContentFile(dummy_dataset_content))
            dataset_1.save()

        # 9. Create Official Generated Reports (PDF & JSON)
        report_number = "REP-20260816-DEMO1"
        report_pdf_rel = f"reports/{report_number}.pdf"
        report_pdf_abs = os.path.join(settings.MEDIA_ROOT, report_pdf_rel)

        report_payload = {
            'report_number': report_number,
            'title': 'Applied Mathematics Midterm Examination Integrity Audit',
            'exam_hall_name': hall_a.name,
            'camera_code': cam_1.camera_code,
            'video_filename': video_1.original_filename,
            'generated_by_name': investigator_user.get_full_name(),
            'ai_engine_version': 'RF-DETR + SAM2 (v2.4.0)',
            'summary': 'Automated video analytics identified 3 irregularity incidents with 1 confirmed critical-risk smartphone violation requiring academic committee action.',
            'metrics': {
                'total_incidents': 3,
                'critical_incidents': 1,
                'high_incidents': 1,
                'medium_incidents': 1,
                'low_incidents': 0,
                'average_risk_score': 72.7,
            },
            'incidents': [
                {
                    'id': str(inc_1.id),
                    'incident_type': inc_1.incident_type,
                    'severity': inc_1.severity,
                    'risk_score': inc_1.risk_score,
                    'confidence': inc_1.confidence,
                    'start_timestamp': inc_1.start_timestamp,
                    'end_timestamp': inc_1.end_timestamp,
                    'duration': inc_1.duration,
                    'status': inc_1.status,
                    'description': inc_1.description,
                    'notes': inc_1.reviewer_notes,
                },
                {
                    'id': str(inc_2.id),
                    'incident_type': inc_2.incident_type,
                    'severity': inc_2.severity,
                    'risk_score': inc_2.risk_score,
                    'confidence': inc_2.confidence,
                    'start_timestamp': inc_2.start_timestamp,
                    'end_timestamp': inc_2.end_timestamp,
                    'duration': inc_2.duration,
                    'status': inc_2.status,
                    'description': inc_2.description,
                    'notes': inc_2.reviewer_notes,
                },
                {
                    'id': str(inc_3.id),
                    'incident_type': inc_3.incident_type,
                    'severity': inc_3.severity,
                    'risk_score': inc_3.risk_score,
                    'confidence': inc_3.confidence,
                    'start_timestamp': inc_3.start_timestamp,
                    'end_timestamp': inc_3.end_timestamp,
                    'duration': inc_3.duration,
                    'status': inc_3.status,
                    'description': inc_3.description,
                    'notes': inc_3.reviewer_notes,
                }
            ]
        }

        ReportGeneratorService.generate_pdf_report(report_payload, report_pdf_abs)

        IncidentReport.objects.get_or_create(
            report_number=report_number,
            defaults={
                'title': 'Applied Mathematics Midterm Examination Integrity Audit',
                'video': video_1,
                'exam_hall': hall_a,
                'camera': cam_1,
                'generated_by': investigator_user,
                'format': ReportFormat.PDF,
                'file': report_pdf_rel,
                'status': ReportStatus.GENERATED,
                'summary': report_payload['summary'],
                'metrics': report_payload['metrics'],
                'filter_params': {'video_id': str(video_1.id)},
            }
        )

        self.stdout.write(self.style.SUCCESS("[OK] Official ReportLab PDF audit report compiled"))

        self.stdout.write(self.style.SUCCESS("\n========================================================"))
        self.stdout.write(self.style.SUCCESS("HACKATHON DEMO DATA SEEDED SUCCESSFULLY!"))
        self.stdout.write(self.style.SUCCESS("========================================================"))
        self.stdout.write(self.style.SUCCESS("Default Credentials for Demo:"))
        self.stdout.write(self.style.SUCCESS("- Admin:        admin@examshield.local        / Admin@123"))
        self.stdout.write(self.style.SUCCESS("- Investigator: investigator@examshield.local / Investigator@123"))
        self.stdout.write(self.style.SUCCESS("- Operator:     operator@examshield.local     / Operator@123"))
        self.stdout.write(self.style.SUCCESS("========================================================\n"))
