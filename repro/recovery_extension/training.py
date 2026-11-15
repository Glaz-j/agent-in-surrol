"""Combine two-seed and eight-seed evidence without relabeling or test access."""
from repro.program_learning.artifacts import digest
from repro.recovery_joint.applicability import fit
from repro.recovery_joint.compiler import body_digest


def merge(objects, cases, prefix_records, prefix_samples, extension_records, extension_samples, fit_parameters):
    names = {b['id'] for b in objects['bodies']}
    if len(names) != len(objects['bodies']) or any(set(x) != names for x in (
            prefix_records, prefix_samples, extension_records, extension_samples)):
        raise ValueError('every body needs both training dispositions')
    allowed = {phase: {c['id']: c for c in cases if c['phase'] == phase} for phase in ('prefix', 'extension')}
    if (len(allowed['prefix']) != 6 or len(allowed['extension']) != 24
            or set(allowed['prefix']) & set(allowed['extension'])
            or any(c['split'] != 'development' for group in allowed.values() for c in group.values())):
        raise ValueError('frozen two-plus-eight-seed development plan required')
    sources = {'prefix': (prefix_records, prefix_samples), 'extension': (extension_records, extension_samples)}
    merged_records, merged_samples = {}, {}
    for body in objects['bodies']:
        name, h = body['id'], body_digest(body['body'])
        rows, dispositions, source_bindings = [], {}, {}
        for phase, (records, samples) in sources.items():
            record, group = records[name], samples[name]
            if record['body_sha256'] != h:
                raise ValueError('training record belongs to a different body')
            dispositions[phase] = record['status']
            for row in group:
                parts = row['id'].rsplit('/', 3)
                if len(parts) != 4 or parts[0] != 'body-'+h or parts[3] != 'check' or parts[1] not in allowed[phase]:
                    raise ValueError('sample is outside its frozen development phase or body')
                case = allowed[phase][parts[1]]
                if row['cluster'] != case['cluster'] or row['body_sha256'] != h:
                    raise ValueError('sample cluster or body binding differs')
            if record['status'] == 'fitted':
                model = fit(group, h, **fit_parameters)
                if model != record['model'] or record['retained_samples'] != len(group) or record['excluded_samples']:
                    raise ValueError('phase training model or sample accounting differs')
                if (set(record['controls']) != set(allowed[phase])
                        or not all(r['valid'] for r in record['controls'].values())
                        or record['native_attempts'] != len(record['controls'])+len(group)):
                    raise ValueError('fitted phase lacks complete planned scene execution')
            elif record['status'] not in ('incomplete_training', 'compilation_rejected') or record['model'] is not None:
                raise ValueError('invalid incomplete-training disposition')
            source_bindings[phase] = {'record_sha256': digest(record), 'samples_sha256': digest(group),
                                     'sample_count': len(group)}
            rows.extend(group)
        if len({r['id'] for r in rows}) != len(rows):
            raise ValueError('duplicate merged training evidence')
        complete = all(status == 'fitted' for status in dispositions.values())
        model = fit(rows, h, **fit_parameters) if complete else None
        merged_samples[name] = rows
        merged_records[name] = {
            'status': 'fitted' if complete else 'incomplete_training', 'body_sha256': h,
            'model': model, 'sources': source_bindings, 'phase_dispositions': dispositions,
            'retained_samples': len(rows), 'clusters': len({r['cluster'] for r in rows}),
            'new_native_attempts': 0, 'new_model_attempts': 0,
            'scope': 'Exact prefix labels followed by exact extension labels; no old-body label reuse, '
                     'reweighting by validation, or calibration/screening labels. Phase-local result paths '
                     'remain relative to the source run identified by the extension manifest.'}
    return merged_records, merged_samples
