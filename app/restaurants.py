"""Restaurant lookup. Origin coordinates and search responses are never persisted."""
import math
from concurrent.futures import ThreadPoolExecutor
import os
import re
from pathlib import Path
from dotenv import dotenv_values
from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import operations as ops, sessions, ranking

profile_reads = ThreadPoolExecutor(max_workers=4, thread_name_prefix='place-profile')
router = APIRouter(tags=['주변 음식점'])
KEY = os.getenv('KAKAO_REST_API_KEY') or None
ENV_FILE = Path(__file__).resolve().parents[1]/'.env'
client = httpx.Client(base_url='https://dapi.kakao.com/v2/', trust_env=False,
                      follow_redirects=False, timeout=5)
ENDPOINTS = {'staticmap':'maps/staticmap','keyword':'local/search/keyword.json','walk':'routing/walk','transit':'routing/publictraffic'}
LIMITS = {'staticmap':900,'keyword':5000,'walk':900,'transit':900}


class Point(BaseModel):
    model_config = ConfigDict(extra='forbid',allow_inf_nan=False)
    x:float=Field(ge=124,le=132)
    y:float=Field(ge=33,le=39)


class Search(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    dish:str=Field(min_length=1,max_length=36,pattern=r'^[가-힣ㄱ-ㅎㅏ-ㅣa-zA-Z0-9 ·()_-]+$')
    origin:str=Field(default='',max_length=50)
    point:Point|None=None
    radius:Literal[500,1000,2000,3000,5000,10000]=2000
    include_map:bool=False
    local_only:bool=False
    sort:Literal['accuracy','distance','time','rating','count','verified']='accuracy'
    mode:Literal['none','walk','transit']='none'
    minutes:Literal[10,20,30,45]=30

    @field_validator('origin','dish')
    @classmethod
    def clean_query(cls, value):
        return ' '.join(value.split())

    @model_validator(mode='after')
    def origin_required(self):
        if self.sort=='time' and self.mode=='none':
            raise ValueError('Select a route mode')
        if bool(self.origin)==bool(self.point):
            raise ValueError('Choose one origin')
        return self


def reserve(kind):
    if LIMITS[kind]<=0:
        raise HTTPException(429,'오늘의 검색 한도에 도달했어요.')
    ops.reserve('kakao_'+kind,LIMITS[kind])


def fetch(kind,params):
    # A first key can be added in VS Code while the local server is already running.
    key=KEY if KEY is not None else dotenv_values(ENV_FILE,interpolate=False).get('KAKAO_REST_API_KEY')
    if not key or not key.isascii() or not key.isalnum():
        raise HTTPException(503,'카카오맵 연결 설정이 필요합니다. 아래 지도 검색을 이용하세요.')
    reserve(kind)
    try:
        r=client.get(ENDPOINTS[kind],params=params,headers={'Authorization':'KakaoAK '+key})
        if r.status_code in (401,403):
            raise HTTPException(503,'카카오 REST API 키와 카카오맵 사용 설정을 확인하세요.')
        error=r.json() if r.status_code==400 else {}
        if r.status_code==429 or (isinstance(error,dict) and str(error.get('code'))=='-10'):
            raise HTTPException(429,'카카오맵 호출 한도에 도달했어요. 잠시 후 다시 시도하세요.')
        r.raise_for_status()
        if kind=='staticmap':
            if not r.content.startswith(b'\x89PNG\r\n\x1a\n'):
                raise ValueError()
            return r.content
        data=r.json()
        if not isinstance(data,dict):raise ValueError()
        return data
    except (httpx.HTTPError,ValueError):
        raise HTTPException(502,'카카오맵에 연결하지 못했습니다. 잠시 후 다시 검색하세요.') from None


def lookup(**params):
    docs=fetch('keyword',params).get('documents')
    if not isinstance(docs,list):
        raise HTTPException(502,'장소 검색 결과를 확인할 수 없어요.')
    found={}
    for row in docs:
        if not isinstance(row,dict):continue
        try:
            point=Point(x=row['x'],y=row['y'])
            pid=str(row['id'])
            name=str(row['place_name']).strip()
            if not name or not re.fullmatch('[0-9]{1,20}',pid):continue
            if params.get('category_group_code') and row.get('category_group_code')!=params['category_group_code']:
                continue
            item=dict(name=name,address=row.get('road_address_name') or row.get('address_name') or '',
                      point=point.model_dump())
            if 'radius' in params:
                dist=int(row['distance'])
                if not 0<=dist<=params['radius']:continue
                phone=str(row.get('phone',''))
                item.update(id=pid,meters=dist,category=str(row.get('category_name','')).split('>')[-1].strip(),
                            phone=phone if re.fullmatch(r'[0-9+-]{6,20}',phone) else '',
                            minutes=None,review_key=('kakao:'+pid+'|'+name)[:80])
            found.setdefault(pid,item)
        except (KeyError,TypeError,ValueError):
            continue
    return list(found.values())


def travel(mode,point,target):
    data=fetch(mode,dict(start_x=point.x,start_y=point.y,end_x=target['x'],end_y=target['y']))
    if data.get('status') in ('SAME_POINT','EQUAL_POINTS'):return 0
    if data.get('status') not in ('OK','NO_RESULTS','STARTNODES_NULL','ENDNODES_NULL','TOO_FAR_AWAY','START_LINK_NOT_FOUND','END_LINK_NOT_FOUND'):
        raise HTTPException(502,'경로 응답을 확인하지 못했어요.')
    paths=[data.get('route')] if mode=='walk' else data.get('routes')
    seconds=[]
    for path in paths or []:
        if not isinstance(path,dict):continue
        details=path.get('properties')
        if not isinstance(details,dict):continue
        duration=details.get('totalTime')
        if type(duration) is int and duration>=0:seconds.append(duration)
    return math.ceil(min(seconds)/60) if seconds else None


class MapView(BaseModel):
    model_config=ConfigDict(extra='forbid')
    center:Point
    level:int=Field(ge=1,le=13,strict=True)


@router.post('/api/places/map',response_class=Response)
def map_image(view:MapView,request:Request):
    sessions.rate_limit(request,'place-map',30,60)
    image=fetch('staticmap',dict(center=f'{view.center.x},{view.center.y}',
                                lv=view.level,size='500x400',scale=2,format='png'))
    return Response(image,media_type='image/png')


@router.post('/api/places')
def restaurants(q:Search,request:Request):
    sessions.rate_limit(request,'places',25,60)
    origin=q.point
    label=''
    if q.origin:
        opts={'category_group_code':'SW8'} if q.origin.endswith('역') else {}
        matches=lookup(query=q.origin,size=5,**opts)
        if not matches:
            raise HTTPException(404,'출발지를 찾지 못했어요. 지역과 역 이름을 함께 입력해 보세요.')
        if len(matches)>1:return {'origins':matches}
        origin=Point(**matches[0]['point'])
        label=matches[0]['name']
    profile = profile_reads.submit(ranking.profile, request) if sessions.cookie_key(request) else None
    config=ranking.settings()
    q.dish = ranking.canonical_dish(q.dish, config.rules)
    rule=config.rules.get(q.dish,ranking.Rule())
    params=dict(category_group_code='FD6',x=origin.x,y=origin.y,radius=q.radius,
                sort='distance' if q.sort=='distance' else 'accuracy',size=15)
    items={}
    terms = {}
    for word in [q.dish, *rule.aliases]:
        if ranking.norm(word):
            terms.setdefault(ranking.norm(word),word.strip())
    for term in list(terms.values())[:3]:
        try:
            for item in lookup(query=term,**params):
                items.setdefault(item['id'],item)
        except HTTPException:
            if term==q.dish:raise
            break
        strong=0
        for item in items.values():
            direct,alias,cat,related,negative=ranking.features(q.dish,rule,item)
            if item['id'] in rule.blocked:continue
            if item['id'] in rule.verified or ((direct or alias or cat or related) and not negative):strong+=1
        if strong>=10:break
    rows,source=ranking.rank(q,list(items.values()),config,profile.result() if profile else {})
    ops.count('search')
    note=''
    sorted_by_time=False
    if q.mode!='none' and rows:
        shortlist=rows[:5]
        unknown=0
        for row in shortlist:
            try:
                row['minutes']=travel(q.mode,origin,row['point'])
            except HTTPException:
                note='경로 조회가 중단되어 시간 필터를 적용하지 않았어요. 직선거리를 확인하세요.'
                for p in rows:p['minutes']=None
                if q.sort=='time':ranking.order(rows,'distance')
                break
            if row['minutes'] is None:unknown+=1
        else:
            rows=[r for r in shortlist if r['minutes'] is not None and r['minutes']<=q.minutes]
            for p in rows:ranking.score(p,q,config.weights)
            ranking.order(rows,q.sort)
            sorted_by_time=q.sort=='time'
            note=f'검색 상위 {len(shortlist)}곳의 예상 이동 시간을 확인했어요. {q.minutes}분 이내 결과만 표시합니다.'
            if unknown:note+=f' 경로 미확인 {unknown}곳은 제외했어요.'
    rows=rows[:10]
    for row in rows:
        if not q.include_map:row.pop('point',None)
        row.pop('_factors',None)
    return dict(**({'origin_point':origin.model_dump()} if q.include_map else {}),places=rows,analysis=source,source='카카오맵',origin=label,note=note,sorted_by_time=sorted_by_time)
