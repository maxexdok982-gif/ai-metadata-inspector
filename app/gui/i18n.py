LANGUAGE = "en"


RU = {
    "Scanner": "Сканер",
    "Results": "Результаты",
    "Raw metadata": "Метаданные",
    "History": "История",
    "Settings": "Настройки",
    "Document analysis": "Анализ документов",
    "Offline forensic metadata inspection": "Локальная техническая экспертиза",
    "Drag & Drop documents": "Перетащите документы сюда",
    "Select files": "Выбрать файлы",
    "Select documents": "Выбор документов",
    "Select report directory": "Папка для отчётов",
    "AI markers": "Маркеры ИИ",
    "Software markers": "Стороннее ПО",
    "Timestamp findings": "Аномалии дат",
    "Structure findings": "Структура",
    "Provenance findings": "Происхождение",
    "Integrity": "Целостность",
    "Technical findings": "Технические находки",
    "No document selected": "Документ не выбран",
    "Select a file to begin analysis": "Выберите файл для анализа",
    "Export report": "Экспорт отчёта",
    "Copy JSON": "Копировать JSON",
    "Rule": "Правило",
    "Severity": "Уровень",
    "Finding": "Находка",
    "Source": "Источник",
    "Evidence": "Свидетельство",
    "Ready": "Готово",
    "Completed": "Завершён",
    "Partial": "Неполный",
    "Unverified": "Не подтверждена",
    "Scan finished": "Анализ завершён",
    "Scanning documents...": "Анализ документов...",
    "Cancel scan": "Отменить анализ",
    "Cancelling...": "Отмена...",
    "Scan stopped": "Анализ остановлен",
    "Scan running": "Выполняется анализ",
    "Complete the current scan before closing": "Завершите анализ перед закрытием",
    "Analysis incomplete. Review errors and limitations in the raw metadata.": "Анализ неполный. Проверьте ошибки и ограничения в метаданных.",
    "AI-related references detected. Additional verification is required.": "Обнаружены упоминания ИИ. Требуется дополнительная проверка.",
    "No known AI markers detected in the inspected metadata. This does not prove absence of AI.": "Известные маркеры ИИ не обнаружены. Это не доказывает отсутствие ИИ.",
    "Enable local scan history": "Сохранять историю проверок",
    "History is stored locally and may contain confidential metadata.": "История хранится локально и может содержать конфиденциальные данные.",
    "Interface language": "Язык интерфейса",
    "Restart application to apply language": "Перезапустите программу для смены языка",
    "Clear history": "Очистить историю",
    "Refresh": "Обновить",
    "Open result": "Открыть результат",
    "Scan history": "История проверок",
    "History cleared": "История очищена",
    "Delete all saved scan results?": "Удалить все сохранённые результаты?",
    "Reports exported": "Отчёты сохранены",
    "Export error": "Ошибка экспорта",
    "History error": "Ошибка истории",
}


RU.update(
    {
        "Metadata Cleaner": "Очистка метаданных",
        "Personal metadata cleanup": "Очистка персональных метаданных",
        "A separate copy is created. The original file is preserved.": "Создаётся отдельная копия. Оригинал сохраняется.",
        "Save cleaned copy": "Сохранить очищенную копию",
        "No eligible fields": "Нет доступных для очистки полей",
        "Processing...": "Обработка...",
        "All categories": "Все категории",
        "All levels": "Все уровни",
        "Search findings...": "Поиск находок...",
        "ai_marker": "Маркеры ИИ",
        "software": "Программное обеспечение",
        "timestamp": "Даты",
        "structure": "Структура",
        "integrity": "Целостность",
        "signature": "Подписи",
        "INFO": "Информация",
        "LOW": "Низкий",
        "MEDIUM": "Средний",
        "HIGH": "Высокий",
    }
)


def set_language(language):

    global LANGUAGE

    LANGUAGE = language if language in ("en", "ru") else "en"


def t(text):

    if LANGUAGE == "ru":
        return RU.get(text, text)

    return text


def translate_widgets(root):
    """Переводит статические элементы интерфейса."""

    from PySide6.QtWidgets import (
        QCheckBox,
        QLabel,
        QPushButton,
        QTableWidget,
    )

    for widget_type in (QLabel, QPushButton, QCheckBox):
        for widget in root.findChildren(widget_type):
            widget.setText(t(widget.text()))

    for table in root.findChildren(QTableWidget):
        for column in range(table.columnCount()):
            item = table.horizontalHeaderItem(column)

            if item is not None:
                item.setText(t(item.text()))
