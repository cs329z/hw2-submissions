def apply(accounts, event):
    if event['kind'] == 'deposit':
        a = accounts.setdefault(event['account'], {'balance': 0, 'seq': 0})
        a['balance'] += event['amount']
        a['seq'] = event['seq']
        return True
    a = accounts.setdefault(event['source'], {'balance': 0, 'seq': 0})
    b = accounts.setdefault(event['target'], {'balance': 0, 'seq': 0})
    if a['balance'] < event['amount']:
        return False
    a['balance'] -= event['amount']
    b['balance'] += event['amount']
    a['seq'], b['seq'] = event['source_seq'], event['target_seq']
    return True
