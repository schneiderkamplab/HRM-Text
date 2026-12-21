import json
import numpy as np
from scripts.select_prelude_length import select


def test_drop_whole_examples_at_shifted_limit_and_keep_duplicates(tmp_path):
    source=tmp_path/'source';epoch=source/'epoch_0';epoch.mkdir(parents=True)
    values={'inst_start':[0,0,10,20],'inst_len':[4,4,7,1],
            'resp_start':[4,4,17,21],'resp_len':[5,5,3,9],'category_id':[2,2,3,4]}
    # Input lengths 8,8,9,9: keep both duplicates exactly at the limit.
    for k,v in values.items():np.save(epoch/(k+'.npy'),np.array(v,dtype=np.int64))
    tokens=np.arange(30,dtype=np.int32);np.save(source/'tokens.npy',tokens)
    (source/'metadata.json').write_text(json.dumps({'total_length':34,'max_seq_len':10,'source_rows':4}))
    target=tmp_path/'selected';report=select(source,target,8,chunk_rows=1)
    assert report['counts']=={'kept_rows':2,'kept_input_tokens':16,'kept_supervised_tokens':10,
                             'dropped_rows':2,'dropped_input_tokens':18,'dropped_supervised_tokens':12}
    assert np.load(target/'epoch_0/original_epoch_rows.npy').tolist()==[0,1]
    assert np.load(target/'epoch_0/resp_len.npy').tolist()==[5,5]
    np.testing.assert_array_equal(np.load(target/'tokens.npy'),tokens)
    m=json.loads((target/'metadata.json').read_text())
    assert m['max_seq_len']==9 and m['total_length']==16 and m['training_ready'] is False
    assert report['by_source_category']['3']['dropped_rows']==1
