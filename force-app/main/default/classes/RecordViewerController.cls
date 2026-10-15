@RestResource(urlMapping='/recordViewer/records')
global with sharing class RecordViewerController {
    private static final Integer MAX_PAGE_SIZE = 200;

    global class RecordPage {
        public Integer total;
        public List<SObject> records = new List<SObject>();
    }

    public class RecordViewerException extends Exception {}

    @HttpGet
    global static RecordPage getRecords() {
        Map<String, String> params = RestContext.request.params;
        String objectName = params.get('objectName');
        Map<String, Schema.SObjectField> fieldMap = getFieldMap(objectName);
        List<String> fields = requireFields(fieldMap, params.get('fields'));
        String orderBy = requireFields(fieldMap, params.get('orderBy'))[0];
        Integer start = parseInteger(params.get('start'), 0, null);
        Integer pageSize = parseInteger(params.get('pageSize'), 1, MAX_PAGE_SIZE);

        String query = 'SELECT ' + String.join(fields, ', ') + ' FROM ' + objectName + ' ORDER BY ' + orderBy + ', Id';
        Database.PaginationCursor cursor = Database.getPaginationCursor(query, AccessLevel.USER_MODE);

        RecordPage page = new RecordPage();
        page.total = cursor.getNumRecords();
        if (start < page.total) {
            page.records = cursor.fetchPage(start, Math.min(pageSize, page.total - start)).getRecords();
        }
        return page;
    }

    private static Map<String, Schema.SObjectField> getFieldMap(String objectName) {
        Schema.SObjectType objectType = String.isBlank(objectName) ? null : Schema.getGlobalDescribe().get(objectName);
        if (objectType == null) {
            throw new RecordViewerException('Unknown object: ' + objectName);
        }
        return objectType.getDescribe().fields.getMap();
    }

    private static List<String> requireFields(Map<String, Schema.SObjectField> fieldMap, String value) {
        if (String.isBlank(value)) {
            throw new RecordViewerException('Invalid page request');
        }
        List<String> fields = value.split(',');
        for (String field : fields) {
            if (!fieldMap.containsKey(field)) {
                throw new RecordViewerException('Unknown field: ' + field);
            }
        }
        return fields;
    }

    private static Integer parseInteger(String value, Integer minValue, Integer maxValue) {
        Integer parsed = String.isNotBlank(value) && value.isNumeric() ? Integer.valueOf(value) : null;
        if (parsed == null || parsed < minValue || (maxValue != null && parsed > maxValue)) {
            throw new RecordViewerException('Invalid page request');
        }
        return parsed;
    }
}
