"""Read-only owner timeline derived from the checkpoint's ordered event log."""


def delivery_receipts(history, acknowledged):
    """Count secured deliveries, independently of alert retries and clock resets.

    An interruption invalidates the association with a later collection. Keep
    the original delivery record, but never infer continuous parcel custody.
    """
    confirmed = {(e['session'], e['id']) for e in acknowledged if e['kind'] == 'delivery'}
    records = []
    detected = current = None
    for event in history:
        kind = event['kind']
        if kind in ('tamper', 'controller_recovered', 'sensor_fault', 'parcel_detected'):
            if current:
                current['tracking_ended'] = kind
                current = None
            detected = event if kind == 'parcel_detected' else None
        elif kind == 'delivery':
            key = (event['session'], event['id'])
            current = {
                'session': key[0], 'event_id': key[1],
                'detected_s': detected.get('time') if detected else None,
                'secured_s': event.get('time'), 'collected_s': None,
                'tracking_ended': None, 'acknowledged': key in confirmed,
            }
            records.append(current)
            detected = None
        elif kind == 'retrieval' and current:
            current['collected_s'] = event.get('time')
            current = None
    return records[::-1]
