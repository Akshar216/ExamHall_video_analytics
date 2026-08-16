import os
from django.http import FileResponse, Http404
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from drf_spectacular.utils import extend_schema, extend_schema_view
from apps.accounts.permissions import IsAdminOrReadOnly
from .models import Dataset
from .serializers import DatasetSerializer


@extend_schema_view(
    list=extend_schema(summary="List all offline datasets"),
    retrieve=extend_schema(summary="Get dataset details and download links"),
    create=extend_schema(summary="Upload a new dataset archive and register metadata"),
    update=extend_schema(summary="Update dataset metadata"),
    partial_update=extend_schema(summary="Partial update dataset metadata"),
    destroy=extend_schema(summary="Delete a dataset"),
)
class DatasetViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing AI training, validation, and benchmarking datasets offline.
    """
    queryset = Dataset.objects.select_related('created_by').all()
    serializer_class = DatasetSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ['dataset_type', 'annotation_format', 'version', 'is_active']
    search_fields = ['name', 'code', 'description']
    ordering_fields = ['created_at', 'sample_count', 'file_size', 'version']

    @extend_schema(summary="Download raw dataset archive file")
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        dataset = self.get_object()
        if not dataset.file or not os.path.exists(dataset.file.path):
            raise Http404("Dataset file is not available on local storage.")

        filename = os.path.basename(dataset.file.name)
        response = FileResponse(open(dataset.file.path, 'rb'), content_type='application/octet-stream')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
