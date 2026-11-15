"""Scoped new-source registration with explicit schema dispatch."""
from contextlib import contextmanager
from unittest.mock import patch

from repro.program_learning import artifacts
from repro.confirmation import program as native_program
from .bundle import SCHEMA,repository_path,verify


@contextmanager
def registered(mapping):
    mapping=dict(mapping)
    if not mapping or any(type(i) is not int or i<100 or i in artifacts.SOURCES for i in mapping):
        raise ValueError('new disjoint source identifiers required')
    bundles={}
    for index,relative in mapping.items():
        bundle=artifacts.read(repository_path(relative))
        if bundle.get('schema')!=SCHEMA or bundle.get('source_id')!=index:
            raise ValueError('source registration differs from bundle')
        if bundle.get('bundle_sha256')!=artifacts.digest({k:v for k,v in bundle.items() if k!='bundle_sha256'}):
            raise ValueError('source registration hash mismatch')
        bundles[index]=bundle
    legacy=native_program.verify_source
    def dispatch(bundle):
        if bundle.get('schema')!=SCHEMA:return legacy(bundle)
        index=bundle.get('source_id')
        if index not in bundles or bundle!=bundles[index]:raise ValueError('unregistered new source')
        return verify(bundle)
    with patch.dict(artifacts.SOURCES,mapping),patch.object(native_program,'verify_source',dispatch):
        yield bundles
