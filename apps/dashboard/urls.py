from django.urls import path
from .views import (
    DashboardSummaryView,
    DashboardAnalyticsView,
    TimelineView,
    HeatmapDataView,
)

urlpatterns = [
    path('dashboard/summary/', DashboardSummaryView.as_view(), name='dashboard-summary'),
    path('dashboard/analytics/', DashboardAnalyticsView.as_view(), name='dashboard-analytics'),
    path('timeline/', TimelineView.as_view(), name='event-timeline'),
    path('heatmap/', HeatmapDataView.as_view(), name='spatial-heatmap'),
]
