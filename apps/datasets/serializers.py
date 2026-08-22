from rest_framework import serializers
from apps.accounts.serializers import UserSerializer
from .models import Dataset


class DatasetSerializer(serializers.ModelSerializer):
    """Serializer for AI training/benchmark datasets."""
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True, default='')
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = Dataset
        fields = [
            'id',
            'name',
            'code',
            'description',
            'version',
            'dataset_type',
            'annotation_format',
            'file',
            'download_url',
            'file_size',
            'sample_count',
            'is_active',
            'metadata',
            'created_by',
            'created_by_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'file_size', 'created_by', 'created_at', 'updated_at']

    def get_download_url(self, obj) -> str:
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(f"/api/datasets/{obj.id}/download/")
            return f"/api/datasets/{obj.id}/download/"
        return ""

    def create(self, validated_data):
        file_obj = validated_data.get('file')
        if file_obj:
            validated_data['file_size'] = file_obj.size
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)
