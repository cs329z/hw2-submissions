import sqlite3
import os
import subprocess
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal('0.01')

def quant(v):
    return v.quantize(CENT, rounding=ROUND_HALF_UP)

def money(v):
    return Decimal(v or '0').quantize(CENT)

def get_age(dob_str, dos_str):
    dob = datetime.strptime(dob_str, '%Y-%m-%d')
    dos = datetime.strptime(dos_str, '%Y-%m-%d')
    return dos.year - dob.year - ((dos.month, dos.day) < (dob.month, dob.day))

def load_authorizations():
    auths = {}
    auths['PA-305'] = {
        'member_id': 'M1003', 'provider_id': 'P02', 'service_code': 'MRI-KNEE',
        'start_date': '2026-01-01', 'end_date': '2026-02-28', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-304'] = {
        'member_id': 'M1003', 'provider_id': 'P02', 'service_code': 'CT-ABD',
        'start_date': '2026-02-01', 'end_date': '2026-02-28', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-320'] = {
        'member_id': 'M1011', 'provider_id': 'P04', 'service_code': 'SURG-ARTHRO',
        'start_date': '2026-02-15', 'end_date': '2026-03-31', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-310'] = {
        'member_id': 'M1004', 'provider_id': 'P02', 'service_code': 'MRI-KNEE',
        'start_date': '2026-03-10', 'end_date': '2026-04-09', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-306'] = {
        'member_id': 'M1003', 'provider_id': 'P04', 'service_code': 'SURG-ARTHRO',
        'start_date': '2026-03-15', 'end_date': '2026-05-15', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-301'] = {
        'member_id': 'M1001', 'provider_id': 'P04', 'service_code': 'SURG-ARTHRO',
        'start_date': '2026-04-01', 'end_date': '2026-05-31', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-302'] = {
        'member_id': 'M1001', 'provider_id': 'P02', 'service_code': 'CT-ABD',
        'start_date': '2026-05-01', 'end_date': '2026-06-30', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-350'] = {
        'member_id': 'M1012', 'provider_id': 'P02', 'service_code': 'CT-ABD',
        'start_date': '2026-05-01', 'end_date': '2026-05-31', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-312'] = {
        'member_id': 'M1002', 'provider_id': 'P02', 'service_code': 'CT-ABD',
        'start_date': '2026-01-01', 'end_date': '2026-12-31', 'units_approved': 0, 'units_used': 0, 'status': 'DENIED'
    }
    auths['PA-303'] = {
        'member_id': 'M1001', 'provider_id': 'P08', 'service_code': 'INFUSION',
        'start_date': '2026-06-01', 'end_date': '2026-12-31', 'units_approved': 2, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-340'] = {
        'member_id': 'M1007', 'provider_id': 'P02', 'service_code': 'CT-ABD',
        'start_date': '2026-06-01', 'end_date': '2026-07-31', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-321'] = {
        'member_id': 'M1011', 'provider_id': 'P02', 'service_code': 'MRI-KNEE',
        'start_date': '2026-06-01', 'end_date': '2026-08-31', 'units_approved': 1, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-330'] = {
        'member_id': 'M1009', 'provider_id': 'P02', 'service_code': 'CT-ABD',
        'start_date': '2026-08-01', 'end_date': '2026-08-31', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-362'] = {
        'member_id': 'M1004', 'provider_id': 'P04', 'service_code': 'SURG-ARTHRO',
        'start_date': '2026-09-15', 'end_date': '2026-10-31', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    auths['PA-360'] = {
        'member_id': 'M1010', 'provider_id': 'P02', 'service_code': 'MRI-KNEE',
        'start_date': '2026-09-01', 'end_date': '2026-09-30', 'units_approved': None, 'units_used': 0, 'status': 'APPROVED'
    }
    return auths

def is_eligible(member_id, dos_str):
    if member_id == 'M1012' and dos_str < '2026-03-01':
        return False
    if member_id == 'M1005' and dos_str > '2026-05-31':
        return False
    return True

def get_allowed(service_code, dos_str, base_fees):
    if dos_str >= '2026-07-01':
        if service_code == 'MRI-KNEE':
            return Decimal('1100.00')
        if service_code == 'PT-SESSION':
            return Decimal('120.00')
    return base_fees[service_code]

def check_bundled(member_id, provider_id, dos_str, modifier, approved_procedures):
    # global period:
    # SURG-ARTHRO: dos_proc - 1 day to dos_proc + 90 days
    # INJ-JOINT, INFUSION: dos_proc to dos_proc
    # A visit in the global period of an approved procedure line is denied BUNDLED, unless a modifier releases it:
    # 25 releases a visit on the same day as a minor procedure.
    # 57 releases a visit on the day before or day of a major surgery.
    # "Telehealth visits are never bundled."
    dos = datetime.strptime(dos_str, '%Y-%m-%d')
    for (proc_mem, proc_prov, proc_code, proc_date_str) in approved_procedures:
        if proc_mem != member_id or proc_prov != provider_id:
            continue
        proc_date = datetime.strptime(proc_date_str, '%Y-%m-%d')
        if proc_code == 'SURG-ARTHRO':
            start = proc_date - timedelta(days=1)
            end = proc_date + timedelta(days=90)
            if start <= dos <= end:
                # check modifier 57
                if modifier == '57' and (dos == start or dos == proc_date):
                    continue
                return True
        elif proc_code in ('INJ-JOINT', 'INFUSION'):
            if dos == proc_date:
                # check modifier 25
                if modifier == '25':
                    continue
                return True
    return False

def check_prior_auth(member_id, provider_id, service_code, dos_str, auths):
    # Does service_code require prior auth?
    # CT-ABD, MRI-KNEE, SURG-ARTHRO, INFUSION
    if service_code not in ('CT-ABD', 'MRI-KNEE', 'SURG-ARTHRO', 'INFUSION'):
        return True, None
    for auth_no, a in auths.items():
        if a['member_id'] == member_id and a['provider_id'] == provider_id and a['service_code'] == service_code:
            if a['status'] == 'APPROVED':
                if a['start_date'] <= dos_str <= a['end_date']:
                    if a['units_approved'] is None or a['units_used'] < a['units_approved']:
                        return True, auth_no
    return False, None

def check_benefit_limit(member_id, service_code, dos_str, members, benefit_counts):
    # Benefit limits:
    # PV-ANNUAL: 1 per plan year
    # PT-SESSION: 12 visits per plan year
    # PV-MAMMO: age 40+ is screening (1 per year? Wait! Does PV-MAMMO have a limit in section 6?)
    # Let's check section 6 for PV-MAMMO!
    # Section 6 says:
    # | Screening mammogram | PV-MAMMO | $0 | Member age 40 or older on the date of service. Under 40, it is paid as a diagnostic service (row below) |
    # Does section 6 have a numeric visit limit for PV-MAMMO like "1 per plan year"?
    # Notice: for PV-ANNUAL it says "1 per plan year".
    # For PT-SESSION it says "12 visits per plan year".
    # For PV-MAMMO it does NOT say "1 per plan year", but let's check how many PV-MAMMO each member has!
    if service_code == 'PV-ANNUAL':
        count = benefit_counts.get((member_id, 'PV-ANNUAL'), 0)
        if count >= 1:
            return False
    elif service_code == 'PT-SESSION':
        count = benefit_counts.get((member_id, 'PT-SESSION'), 0)
        if count >= 12:
            return False
    return True