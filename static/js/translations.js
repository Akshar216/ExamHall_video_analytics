const translations = {
    en: {
        // Global / Nav / Sidebar
        nav_dashboard: "Dashboard",
        nav_analytics: "Analytics",
        nav_upload: "Upload",
        nav_reports: "Reports",
        nav_settings: "Settings",
        logout: "Logout",
        search_placeholder: "search",

        // Dashboard Page
        stat_active_sessions: "Active Sessions",
        stat_high_risk_alerts: "Unresolved High-Risk Alerts",
        stat_detection_time: "Average Detection Time",
        chart_severity_title: "Alert by Severity (Last 7 Days)",
        total_alerts: "Total Alerts",
        weekly_trend: "Weekly Trend: ↑ 12% High Risk",
        chart_activity_title: "Alert Activity (Last 24hrs)",
        realtime_timeline: "[ Real-time Activity Timeline ]",
        recent_alerts_title: "Recent High-Priority Alerts",
        search_alerts_placeholder: "search alerts",
        th_id: "ID",
        th_session_name: "Session Name",
        th_user: "User",
        th_violation_type: "Violation Type",
        th_severity: "Severity",
        th_time: "Time",
        th_agent: "Agent",
        th_action: "Action",
        badge_high: "High",
        badge_medium: "Medium",
        btn_view: "View",
        btn_escalate: "Escalate",

        // Analytics Page
        current_analysis_label: "CURRENT ANALYSIS : CAMERA",
        pill_raw_video: "RAW VIDEO",
        pill_face_detection: "FACE DETECTION",
        video_stream_placeholder: "[ RF-DETR Analysis Stream / Raw Video ]",
        btn_review: "REVIEW",
        widget_total_students: "TOTAL STUDENT COUNT",
        widget_cheat_prob: "ACTIVE CHEAT PROBABILITY",
        risk_low: "LOW RISK",
        risk_calculated_change: "53% Calculated Change",
        widget_db_connection: "DATABASE CONNECTION",
        db_connected: "CONNECTED",
        db_disconnected: "DISCONNECTED",
        incident_feed_title: "INCIDENT FEED",
        status_active: "ACTIVE",
        awaiting_telemetry: "Awaiting RF-DETR telemetry...",
        session_integrity: "SESSION INTEGRITY",
        btn_generate_report: "GENERATE REPORT",

        // Modal Elements
        modal_incident_id: "INCIDENT ID: #alt-9101",
        modal_critical: "CRITICAL (96% CONF)",
        modal_title: "Sudden Unapproved Wrist Motion",
        modal_hall_overhead: "Auditorium Big Hall - Overhead",
        modal_wrist_motion: "WRIST MOTION 96%",
        modal_frame_timestamp: "FRAME TIMESTAMP: 17:53:49.320",
        modal_candidate_details: "Candidate Details",
        modal_verified: "VERIFIED ENROLLMENT",
        modal_candidate_name: "Candidate 7",
        modal_exam_name: "Exam: CS402 Machine Learning",
        modal_audit_title: "AI PROCTOR AUDIT LOGS",
        modal_audit_desc: "ByteTrack spatial vector detected unauthorized hand movement under desk. Spatial keypoint vectors confirm suspicious arm posture beneath the table line for 4.8s. Confidence rating exceeds auto-dispatch threshold (>85%).",
        modal_export_pdf: "Export PDF Audit Report",
        modal_done: "Done"
    },
    hi: {
        // Global / Nav / Sidebar
        nav_dashboard: "डैशबोर्ड",
        nav_analytics: "विश्लेषण",
        nav_upload: "अपलोड",
        nav_reports: "रिपोर्ट",
        nav_settings: "सेटिंग्स",
        logout: "लॉग आउट",
        search_placeholder: "खोजें",

        // Dashboard Page
        stat_active_sessions: "सक्रिय सत्र",
        stat_high_risk_alerts: "अनसुलझे उच्च-जोखिम अलर्ट",
        stat_detection_time: "औसत पहचान समय",
        chart_severity_title: "गंभीरता के अनुसार अलर्ट (पिछले 7 दिन)",
        total_alerts: "कुल अलर्ट",
        weekly_trend: "साप्ताहिक रुझान: ↑ 12% उच्च जोखिम",
        chart_activity_title: "अलर्ट गतिविधि (पिछले 24 घंटे)",
        realtime_timeline: "[ वास्तविक समय गतिविधि समयरेखा ]",
        recent_alerts_title: "हालिया उच्च-प्राथमिकता अलर्ट",
        search_alerts_placeholder: "अलर्ट खोजें",
        th_id: "आईडी",
        th_session_name: "सत्र का नाम",
        th_user: "उपयोगकर्ता",
        th_violation_type: "उल्लंघन का प्रकार",
        th_severity: "गंभीरता",
        th_time: "समय",
        th_agent: "एजेंट",
        th_action: "कारवाई",
        badge_high: "उच्च",
        badge_medium: "मध्यम",
        btn_view: "देखें",
        btn_escalate: "बढ़ाएं",

        // Analytics Page
        current_analysis_label: "वर्तमान विश्लेषण: कैमरा",
        pill_raw_video: "रॉ वीडियो",
        pill_face_detection: "चेहरा पहचान",
        video_stream_placeholder: "[ RF-DETR विश्लेषण स्ट्रीम / रॉ वीडियो ]",
        btn_review: "समीक्षा करें",
        widget_total_students: "कुल छात्र संख्या",
        widget_cheat_prob: "सक्रिय नकल संभावना",
        risk_low: "कम जोखिम",
        risk_calculated_change: "53% गणना किया गया बदलाव",
        widget_db_connection: "डेटाबेस कनेक्शन",
        db_connected: "जुड़ा हुआ है",
        db_disconnected: "डिस्कनेक्ट किया गया",
        incident_feed_title: "घटना फ़ीड",
        status_active: "सक्रिय",
        awaiting_telemetry: "RF-DETR टेलीमेट्री की प्रतीक्षा है...",
        session_integrity: "सत्र अखंडता",
        btn_generate_report: "रिपोर्ट जनरेट करें",

        // Modal Elements
        modal_incident_id: "घटना आईडी: #alt-9101",
        modal_critical: "गंभीर (96% कॉन्फ़)",
        modal_title: "अचानक अनधिकृत कलाई की गति",
        modal_hall_overhead: "ऑडिटोरियम बड़ा हॉल - ओवरहेड",
        modal_wrist_motion: "कलाई की गति 96%",
        modal_frame_timestamp: "फ्रेम टाइमस्टॅम्प: 17:53:49.320",
        modal_candidate_details: "उम्मीदवार विवरण",
        modal_verified: "सत्यापित नामांकन",
        modal_candidate_name: "उम्मीदवार 7",
        modal_exam_name: "परीक्षा: CS402 मशीन लर्निंग",
        modal_audit_title: "AI प्रॉक्टर ऑडिट लॉग",
        modal_audit_desc: "बाइटट्रैक स्थानिक वेक्टर ने डेस्क के नीचे अनधिकृत हाथ की गति का पता लगाया। स्थानिक कीपॉइंट वेक्टर 4.8 सेकंड के लिए टेबल लाइन के नीचे संदिग्ध हाथ की मुद्रा की पुष्टि करते हैं।",
        modal_export_pdf: "PDF ऑडिट रिपोर्ट निर्यात करें",
        modal_done: "हो गया"
    },
    es: {
        // Global / Nav / Sidebar
        nav_dashboard: "Tablero",
        nav_analytics: "Analítica",
        nav_upload: "Subir",
        nav_reports: "Informes",
        nav_settings: "Ajustes",
        logout: "Cerrar sesión",
        search_placeholder: "buscar",

        // Dashboard Page
        stat_active_sessions: "Sesiones Activas",
        stat_high_risk_alerts: "Alertas de Alto Riesgo",
        stat_detection_time: "Tiempo Promedio de Detección",
        chart_severity_title: "Alertas por Severidad (Últimos 7 días)",
        total_alerts: "Alertas Totales",
        weekly_trend: "Tendencia Semanal: ↑ 12% Alto Riesgo",
        chart_activity_title: "Actividad de Alertas (Últimas 24h)",
        realtime_timeline: "[ Línea de tiempo de actividad en tiempo real ]",
        recent_alerts_title: "Alertas Recientes de Alta Prioridad",
        search_alerts_placeholder: "buscar alertas",
        th_id: "ID",
        th_session_name: "Nombre de Sesión",
        th_user: "Usuario",
        th_violation_type: "Tipo de Violación",
        th_severity: "Severidad",
        th_time: "Hora",
        th_agent: "Agente",
        th_action: "Acción",
        badge_high: "Alto",
        badge_medium: "Medio",
        btn_view: "Ver",
        btn_escalate: "Escalar",

        // Analytics Page
        current_analysis_label: "ANÁLISIS ACTUAL : CÁMARA",
        pill_raw_video: "VIDEO CRUDO",
        pill_face_detection: "DETECCIÓN DE CARAS",
        video_stream_placeholder: "[ Flujo de Análisis RF-DETR / Video Crudo ]",
        btn_review: "REVISAR",
        widget_total_students: "TOTAL DE ESTUDIANTES",
        widget_cheat_prob: "PROBABILIDAD DE TRAMPA",
        risk_low: "RIESGO BAJO",
        risk_calculated_change: "53% Cambio Calculado",
        widget_db_connection: "CONEXIÓN DE BASE DE DATOS",
        db_connected: "CONECTADO",
        db_disconnected: "DESCONECTADO",
        incident_feed_title: "FLUJO DE INCIDENTES",
        status_active: "ACTIVO",
        awaiting_telemetry: "Esperando telemetría RF-DETR...",
        session_integrity: "INTEGRIDAD DE SESIÓN",
        btn_generate_report: "GENERAR INFORME",

        // Modal Elements
        modal_incident_id: "ID DE INCIDENTE: #alt-9101",
        modal_critical: "CRÍTICO (96% CONF)",
        modal_title: "Movimiento Repentino de Muñeca No Aprobado",
        modal_hall_overhead: "Auditorio Gran Salón - Superior",
        modal_wrist_motion: "MOVIMIENTO DE MUÑECA 96%",
        modal_frame_timestamp: "MARCA DE TIEMPO: 17:53:49.320",
        modal_candidate_details: "Detalles del Candidato",
        modal_verified: "INSCRIPCIÓN VERIFICADA",
        modal_candidate_name: "Candidato 7",
        modal_exam_name: "Examen: CS402 Aprendizaje Automático",
        modal_audit_title: "REGISTROS DE AUDITORÍA DE IA",
        modal_audit_desc: "El vector espacial ByteTrack detectó movimiento no autorizado de manos debajo del escritorio. La calificación de confianza supera el umbral de autoenvío (>85%).",
        modal_export_pdf: "Exportar Informe PDF",
        modal_done: "Listo"
    },
    fr: {
        // Global / Nav / Sidebar
        nav_dashboard: "Tableau de bord",
        nav_analytics: "Analytique",
        nav_upload: "Téléarier",
        nav_reports: "Rapports",
        nav_settings: "Paramètres",
        logout: "Se déconnecter",
        search_placeholder: "rechercher",

        // Dashboard Page
        stat_active_sessions: "Sessions Actives",
        stat_high_risk_alerts: "Alertes Haut Risque Non Résolues",
        stat_detection_time: "Temps Moyen de Détection",
        chart_severity_title: "Alertes par Gravité (7 derniers jours)",
        total_alerts: "Total des Alertes",
        weekly_trend: "Tendance Hebdomadaire : ↑ 12% Haut Risque",
        chart_activity_title: "Activité des Alertes (24 dernières heures)",
        realtime_timeline: "[ Chronologie d'activité en temps réel ]",
        recent_alerts_title: "Alertes Prioritaires Récentes",
        search_alerts_placeholder: "rechercher des alertes",
        th_id: "ID",
        th_session_name: "Nom de Session",
        th_user: "Utilisateur",
        th_violation_type: "Type de Violation",
        th_severity: "Gravité",
        th_time: "Heure",
        th_agent: "Agent",
        th_action: "Action",
        badge_high: "Élevé",
        badge_medium: "Moyen",
        btn_view: "Voir",
        btn_escalate: "Éscaler",

        // Analytics Page
        current_analysis_label: "ANALYSE ACTUELLE : CAMÉRA",
        pill_raw_video: "VIDÉO BRUTE",
        pill_face_detection: "DÉTECTION FACIALE",
        video_stream_placeholder: "[ Flux d'analyse RF-DETR / Vidéo brute ]",
        btn_review: "VÉRIFIER",
        widget_total_students: "NOMBRE TOTAL D'ÉTUDIANTS",
        widget_cheat_prob: "PROBABILITÉ DE TRICHE ACTIVE",
        risk_low: "RISQUE FAIBLE",
        risk_calculated_change: "53% Changement Calculé",
        widget_db_connection: "CONNEXION À LA BASE DE DONNÉES",
        db_connected: "CONNECTÉ",
        db_disconnected: "DÉCONNECTÉ",
        incident_feed_title: "FLUX D'INCIDENTS",
        status_active: "ACTIF",
        awaiting_telemetry: "En attente de télémétrie RF-DETR...",
        session_integrity: "INTÉGRITÉ DE LA SESSION",
        btn_generate_report: "GÉNÉRER UN RAPPORT",

        // Modal Elements
        modal_incident_id: "ID D'INCIDENT : #alt-9101",
        modal_critical: "CRITIQUE (96% CONF)",
        modal_title: "Mouvement Soudain du Poignet Non Approuvé",
        modal_hall_overhead: "Grand Hall de l'Auditorium - Supérieur",
        modal_wrist_motion: " MOUVEMENT DU POIGNET 96%",
        modal_frame_timestamp: "HORODATAGE DE CADRE : 17:53:49.320",
        modal_candidate_details: "Détails du Candidat",
        modal_verified: "INSCRIPTION VÉRIFIÉE",
        modal_candidate_name: "Candidat 7",
        modal_exam_name: "Examen : CS402 Apprentissage Automatique",
        modal_audit_title: "JOURNAUX D'AUDIT IA",
        modal_audit_desc: "Le vecteur spatial ByteTrack a détecté un mouvement non autorisé des mains sous le bureau. Le score de confiance dépasse le seuil d'envoi automatique (>85%).",
        modal_export_pdf: "Exporter le Rapport PDF",
        modal_done: "Terminé"
    }
};

function changeLanguage(lang) {
    localStorage.setItem('preferred_language', lang);
    document.querySelectorAll('[data-i18n]').forEach(element => {
        const key = element.getAttribute('data-i18n');
        if (translations[lang] && translations[lang][key]) {
            element.textContent = translations[lang][key];
        }
    });

    document.querySelectorAll('[data-i18n-placeholder]').forEach(element => {
        const key = element.getAttribute('data-i18n-placeholder');
        if (translations[lang] && translations[lang][key]) {
            element.placeholder = translations[lang][key];
        }
    });
}

document.addEventListener('DOMContentLoaded', () => {
    const savedLang = localStorage.getItem('preferred_language') || 'en';
    const selector = document.getElementById('languageSelect');
    if (selector) {
        selector.value = savedLang;
    }
    changeLanguage(savedLang);
});