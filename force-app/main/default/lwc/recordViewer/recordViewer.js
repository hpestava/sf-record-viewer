import { LightningElement, api } from 'lwc';

const EMPTY_VIEW = { label: '', offset: 0, total: 0, columns: [], rows: [] };

export default class RecordViewer extends LightningElement {
    view = EMPTY_VIEW;
    source = '';
    reportedHeight = 0;
    resizeObserver;

    @api
    get recordsJson() {
        return this.source;
    }

    set recordsJson(value) {
        this.source = value;
        this.view = this.buildView(value);
    }

    renderedCallback() {
        if (this.resizeObserver) {
            return;
        }
        const card = this.template.querySelector('lightning-card');
        this.resizeObserver = new ResizeObserver(() => this.reportHeight(card));
        this.resizeObserver.observe(card);
    }

    disconnectedCallback() {
        this.resizeObserver?.disconnect();
    }

    reportHeight(card) {
        const height = Math.ceil(card.getBoundingClientRect().height);
        if (height !== this.reportedHeight) {
            this.reportedHeight = height;
            this.dispatchEvent(
                new CustomEvent('heightchange', { detail: { height }, bubbles: true, composed: true })
            );
        }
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
        const columns = data.columns ?? [];
        return {
            label: data.label ?? '',
            offset: data.offset ?? 0,
            total: data.total ?? (data.rows ?? []).length,
            columns: columns.map((column) => ({ label: column.label, fieldName: column.name, type: 'text' })),
            rows: (data.rows ?? []).map((cells, rowIndex) => {
                const row = { key: rowIndex };
                columns.forEach((column, cellIndex) => {
                    const value = cells[cellIndex];
                    row[column.name] = value === null || value === undefined ? '' : String(value);
                });
                return row;
            })
        };
    }
}
