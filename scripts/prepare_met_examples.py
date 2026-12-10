"""Extract the guide samples directly from the pinned public MET Example ZIP."""
import argparse
from collections import Counter
from contextlib import closing
import csv
import hashlib
import io
import json
from pathlib import Path
import sqlite3
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EXCERPT = ('10465', '55642', '485551', '11470')
FIELDS = ('object_id', 'title', 'artist', 'medium', 'year', 'date', 'image_filename', 'source_url')


def generate(source, archive):
    pin = json.loads((source / 'src/project/resources/starter-collection.json').read_text())
    with archive.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != pin['sha256'] or archive.stat().st_size != pin['archive_bytes']:
        raise ValueError('Unexpected MET Example archive')
    hashes = {}
    with ZipFile(archive) as bundle:
        def read(name):
            data = bundle.read('MET_Example/' + name)
            hashes[name] = hashlib.sha256(data).hexdigest()
            return data

        def table(name):
            db = sqlite3.connect(':memory:')
            db.deserialize(read(name))
            db.execute('PRAGMA query_only=ON')
            db.row_factory = sqlite3.Row
            return closing(db)

        with table('metadata/metadata.db') as db:
            records = {r['object_id']: dict(r) for r in db.execute(
                'SELECT l.target_id AS item_id, t.* FROM table_29e67080cca147159ba5a6d66316ce55 t '
                'JOIN metadata_record_links l ON l.source_id=t.id ORDER BY l.target_id')}
        with table('media/media_index.db') as db:
            files = dict(db.execute('SELECT l.metadata_row_id, a.display_name FROM media_links l '
                                    'JOIN media_assets a ON a.id=l.media_asset_id WHERE l.status="linked"'))
        with table('embeddings/embeddings.db') as db:
            run, artifact = db.execute("SELECT id, artifact_path FROM embedding_runs WHERE state='completed'").fetchone()
            inputs = {r['metadata_row_id']: r['ordinal'] for r in db.execute(
                'SELECT metadata_row_id, ordinal FROM embedding_run_inputs WHERE run_id=?', (run,))}
        with np.load(io.BytesIO(read(artifact)), allow_pickle=False) as data:
            matrix = data['embeddings']
            filenames = data['filenames']
            model = str(data['model_name'])
        snapshot = json.loads(read('presets/snapshots/overview.json'))
        projection = json.loads(read(snapshot['discovery_key']))
        if projection['method_id'] != 'tsne' or projection['discovery_file'] != snapshot['discovery_ref']:
            raise ValueError('Unexpected Overview projection')
        with table(snapshot['discovery_ref']) as db:
            coordinates = {i: (x, y) for i, x, y in db.execute('SELECT metadata_id,x,y FROM coordinates')}
        if (len(records) != 5400 or matrix.shape != (5400, 384) or len(inputs) != 5400
                or set(inputs) != set(coordinates) or len({r['item_id'] for r in records.values()}) != 5400
                or not np.isfinite(matrix).all() or not np.isfinite(list(coordinates.values())).all()):
            raise ValueError('Incomplete MET records, vectors or coordinates')
        for row in records.values():
            if not filenames[inputs[row['item_id']]] == row['image_filename'] == files[row['item_id']]:
                raise ValueError('The vector does not match the linked artwork')
        example = records[EXCERPT[0]]
        image = read('media/media_sources/met_images/' + example['image_filename'])

    examples = ROOT / 'assets/examples'
    def write_csv(name, header, rows):
        with (examples / name).open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(header)
            writer.writerows(rows)

    # The vector download is a preview excerpt. All examples use the same project.
    write_csv('linking-vectors.csv', ['object_id', *(f'v{i}' for i in range(matrix.shape[1]))],
              ([key, *matrix[inputs[records[key]['item_id']]]] for key in EXCERPT))
    write_csv('linking-metadata.csv', FIELDS,
              ([' '.join(row[field].split()) if field == 'title' else row[field] for field in FIELDS] for row in records.values()))
    write_csv('discovery-example.csv', ['item_id', 'object_id', 'medium', 'x', 'y'],
              ([r['item_id'], r['object_id'], r['medium'], *coordinates[r['item_id']]] for r in records.values()))
    (examples / example['image_filename']).write_bytes(image)
    provenance = {
        'collection': pin['collection_id'], 'archive': pin['archive'], 'url': pin['url'],
        'archive_sha256': digest, 'archive_entry_hashes': hashes, 'model': model,
        'vector_object_ids': EXCERPT, 'catalogue_records': len(records),
        'projection': projection['method_id'], 'medium_counts': Counter(r['medium'] for r in records.values()),
        'item_detail': {'object_id': EXCERPT[0], 'item_id': example['item_id'], 'credit': example['source_url']},
    }
    (ROOT / 'scripts/fixtures/met-example.json').write_text(json.dumps(provenance, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--met-archive', type=Path, required=True)
    args = parser.parse_args()
    generate(args.source, args.met_archive)
