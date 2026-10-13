import { LightningElement, api } from 'lwc';

const EMPTY_VIEW = { label: '', columns: [], rows: [] };

export default class RecordViewer extends LightningElement {
    view = EMPTY_VIEW;
    source = '';

    @api
    get recordsJson() {
        return this.source;
    }

    set recordsJson(value) {
        this.source = value;
        this.view = this.buildView(value);
    }

    buildView(value) {
        let data;
        try {
            data = typeof value === 'string' ? JSON.parse(value) : value;
        } catch {
            return EMPTY_VIEW;
        }
        if (!data) {
            return EMPTY_VIEW;
        }
        return {
            label: data.label ?? '',
            columns: data.columns ?? [],
            rows: (data.rows ?? []).map((cells, rowIndex) => ({
                key: rowIndex,
                cells: cells.map((value, cellIndex) => ({ key: cellIndex, value }))
            }))
        };
    }
}
