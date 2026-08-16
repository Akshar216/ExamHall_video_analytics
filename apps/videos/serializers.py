from rest_framework import serializers
from apps.accounts.serializers import UserSerializer
from .models import ExamHall, Camera, Video


class ExamHallSerializer(serializers.ModelSerializer):
    """Serializer for ExamHall resources."""
    camera_count = serializers.IntegerField(source='cameras.count', read_only=True)
    video_count = serializers.IntegerField(source='videos.count', read_only=True)

    class Meta:
        model = ExamHall
        fields = [
            'id',
            'code',
            'name',
            'building',
            'floor',
            'capacity',
            'is_active',
            'camera_count',
            'video_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CameraSerializer(serializers.ModelSerializer):
    """Serializer for CCTV Camera metadata."""
    exam_hall_name = serializers.CharField(source='exam_hall.name', read_only=True)
    exam_hall_code = serializers.CharField(source='exam_hall.code', read_only=True)

    class Meta:
        model = Camera
        fields = [
            'id',
            'exam_hall',
            'exam_hall_name',
            'exam_hall_code',
            'camera_code',
            'name',
            'ip_address',
            'stream_url',
            'location_description',
            'resolution',
            'fps',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class VideoListSerializer(serializers.ModelSerializer):
    """Compact serializer for video listing."""
    camera_code = serializers.CharField(source='camera.camera_code', read_only=True, default=None)
    exam_hall_code = serializers.CharField(source='exam_hall.code', read_only=True, default=None)
    exam_hall_name = serializers.CharField(source='exam_hall.name', read_only=True, default=None)
    uploaded_by_name = serializers.CharField(source='uploaded_by.get_full_name', read_only=True, default='')

    class Meta:
        model = Video
        fields = [
            'id',
            'original_filename',
            'file_size',
            'file_type',
            'duration',
            'resolution',
            'fps',
            'camera',
            'camera_code',
            'exam_hall',
            'exam_hall_code',
            'exam_hall_name',
            'recording_date',
            'upload_date',
            'uploaded_by',
            'uploaded_by_name',
            'processing_status',
            'created_at',
        ]
        read_only_fields = fields


class VideoDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for a single Video resource."""
    camera = CameraSerializer(read_only=True)
    exam_hall = ExamHallSerializer(read_only=True)
    uploaded_by = UserSerializer(read_only=True)
    stored_file_url = serializers.SerializerMethodField()

    class Meta:
        model = Video
        fields = [
            'id',
            'original_filename',
            'stored_file',
            'stored_file_url',
            'file_size',
            'file_type',
            'duration',
            'resolution',
            'fps',
            'total_frames',
            'camera',
            'exam_hall',
            'recording_date',
            'upload_date',
            'uploaded_by',
            'processing_status',
            'metadata',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id', 'file_size', 'file_type', 'duration', 'resolution', 'fps',
            'total_frames', 'upload_date', 'uploaded_by', 'processing_status',
            'created_at', 'updated_at'
        ]

    def get_stored_file_url(self, obj) -> str:
        if obj.stored_file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.stored_file.url)
            return obj.stored_file.url
        return ""


class VideoUploadSerializer(serializers.ModelSerializer):
    """Serializer for uploading raw video footage with metadata."""
    camera_id = serializers.UUIDField(required=False, allow_null=True)
    exam_hall_id = serializers.UUIDField(required=False, allow_null=True)

    class Meta:
        model = Video
        fields = [
            'id',
            'stored_file',
            'camera_id',
            'exam_hall_id',
            'recording_date',
            'metadata',
        ]
        read_only_fields = ['id']

    def validate(self, attrs):
        camera_id = attrs.get('camera_id')
        exam_hall_id = attrs.get('exam_hall_id')

        if camera_id:
            try:
                camera = Camera.objects.get(id=camera_id)
                attrs['camera'] = camera
                if not exam_hall_id:
                    attrs['exam_hall'] = camera.exam_hall
            except Camera.DoesNotExist:
                raise serializers.ValidationError({'camera_id': 'Camera not found.'})

        if exam_hall_id and 'exam_hall' not in attrs:
            try:
                attrs['exam_hall'] = ExamHall.objects.get(id=exam_hall_id)
            except ExamHall.DoesNotExist:
                raise serializers.ValidationError({'exam_hall_id': 'Exam Hall not found.'})

        return attrs

    def create(self, validated_data):
        file_obj = validated_data['stored_file']
        validated_data['original_filename'] = file_obj.name
        validated_data['file_size'] = file_obj.size
        validated_data['file_type'] = getattr(file_obj, 'content_type', 'video/mp4')
        validated_data['uploaded_by'] = self.context['request'].user

        # Pop transient IDs
        validated_data.pop('camera_id', None)
        validated_data.pop('exam_hall_id', None)

        video = super().create(validated_data)
        return video


class VideoProcessTriggerSerializer(serializers.Serializer):
    """Serializer for starting a video analysis job."""
    detection_types = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=lambda: ['PERSON', 'MOBILE_PHONE', 'UNAUTHORIZED_OBJECT', 'ABNORMAL_MOVEMENT', 'SUSPICIOUS_INTERACTION'],
        help_text="List of detection categories to enable"
    )
    confidence_threshold = serializers.FloatField(
        required=False,
        default=0.60,
        min_value=0.1,
        max_value=1.0,
        help_text="Minimum AI detection confidence threshold (0.1 - 1.0)"
    )
    risk_sensitivity = serializers.ChoiceField(
        choices=['LOW', 'STANDARD', 'HIGH'],
        default='STANDARD',
        help_text="Sensitivity profile for risk score calculation"
    )
    enable_sam2_segmentation = serializers.BooleanField(
        default=True,
        help_text="Whether to enable SAM2 video spatio-temporal segmentation"
    )
    roi_coordinates = serializers.JSONField(
        required=False,
        default=dict,
        help_text="Optional bounding polygons/ROIs for exam desks or exclusion areas"
    )
