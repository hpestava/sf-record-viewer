@IsTest
private class RecordViewerControllerTest {
    @TestSetup
    static void createAccounts() {
        List<Account> accounts = new List<Account>();
        for (Integer i = 0; i < 30; i++) {
            accounts.add(new Account(Name = 'Test ' + String.valueOf(i).leftPad(2, '0')));
        }
        insert accounts;
    }

    static RecordViewerController.RecordPage request(Map<String, String> params) {
        RestContext.request = new RestRequest();
        RestContext.request.params.putAll(params);
        return RecordViewerController.getRecords();
    }

    static Map<String, String> accountParams(String start) {
        return new Map<String, String>{
            'objectName' => 'Account',
            'fields' => 'Name,Type',
            'orderBy' => 'Name',
            'start' => start,
            'pageSize' => '25'
        };
    }

    @IsTest
    static void returnsFirstPage() {
        RecordViewerController.RecordPage page = request(accountParams('0'));
        Assert.areEqual(30, page.total);
        Assert.areEqual(25, page.records.size());
        Assert.areEqual('Test 00', page.records[0].get('Name'));
    }

    @IsTest
    static void returnsLastPage() {
        RecordViewerController.RecordPage page = request(accountParams('25'));
        Assert.areEqual(30, page.total);
        Assert.areEqual(5, page.records.size());
        Assert.areEqual('Test 25', page.records[0].get('Name'));
    }

    @IsTest
    static void returnsEmptyPageAfterTheEnd() {
        RecordViewerController.RecordPage page = request(accountParams('100'));
        Assert.areEqual(0, page.records.size());
    }

    @IsTest
    static void rejectsUnknownObject() {
        Map<String, String> params = accountParams('0');
        params.put('objectName', 'NoSuchObject__c');
        assertRejected(params, 'Unknown object');
    }

    @IsTest
    static void rejectsUnknownField() {
        Map<String, String> params = accountParams('0');
        params.put('fields', 'Name,Bad Field');
        assertRejected(params, 'Unknown field');
    }

    @IsTest
    static void rejectsTooLargePage() {
        Map<String, String> params = accountParams('0');
        params.put('pageSize', '5000');
        assertRejected(params, 'Invalid page request');
    }

    @IsTest
    static void rejectsMissingStart() {
        Map<String, String> params = accountParams('0');
        params.remove('start');
        assertRejected(params, 'Invalid page request');
    }

    static void assertRejected(Map<String, String> params, String expectedMessage) {
        try {
            request(params);
            Assert.fail('Expected RecordViewerException');
        } catch (RecordViewerController.RecordViewerException error) {
            Assert.isTrue(error.getMessage().startsWith(expectedMessage), error.getMessage());
        }
    }
}
