* Padrón de personas, hogares y muestra laboral. Ejecutar desde master.do.
version 17
args year raw
local hogar conglome vivienda hogar
local clave `hogar' codperso

* Las variables comunes se leen de la misma lista en ambas implementaciones.
tempname spec
file open `spec' using "spec/variables.txt", text read
file read `spec' line
while r(eof)==0 {
    gettoken modulo campos : line
    local v`modulo' `campos'
    file read `spec' line
}
file close `spec'
if `year'>=2012 local v400 `v400' p419a1 p419a2 p419a3 p419a4 p419a5 p419a8
if `year'<2020 local v500 `v500' p550
else local v500 `v500' p550_1 p550_2 p550_3 p550_4 p550_5 p550_6 p550_7
if inlist(`year',2020,2021) local v500 `v500' tipocuestionario p538a_1 p538a_3
if `year'>=2024 local v500 `v500' p558e1_9 p510a1
else local v500 `v500' ocupinf emplpsec

local folder "`raw'/raw_`year'"
mata: st_local("exists",strofreal(direxists(st_local("folder"))))
if !`exists' local folder "`raw'/`year'"
tempfile m200 m300 m400 m500 msumaria children
foreach mod in 200 300 400 500 sumaria {
    local ids `clave'
    local name enaho01a-`year'-`mod'.dta
    if "`mod'"=="200" local name enaho01-`year'-200.dta
    if "`mod'"=="sumaria" {
        local ids `hogar'
        local name sumaria-`year'.dta
    }
    enaho_find "`folder'" "`name'"
    local path "`r(path)'"
    use `ids' `v`mod'' using "`path'", clear
    isid `ids'
    foreach k of local ids {
        confirm string variable `k'
        assert regexm(`k',"^[0-9]+$")
    }
    if "`mod'"=="500" {
        * Priorizar la revisión del módulo laboral para las estadísticas de empleo.
        rename (estrato p207 p301a) (estrato_500 p207_500 p301a_500)
        capture confirm string variable mes
        if !_rc destring mes, replace
    }
    save "`m`mod''"
}

use "`m200'", clear
gen int anio=`year'
gen byte resident=(p204==1 & p205==2) | (p204==2 & p206==1)
preserve
    keep if resident
    gen byte menor6=inrange(p208a,0,5)
    collapse (max) menor6, by(`hogar')
    save "`children'"
    use "`msumaria'", clear
    merge 1:1 `hogar' using "`children'", keep(1 3)
    tab _merge
    drop _merge
    gen int anio=`year'
    isid `hogar', sort
    save "output/stata/hogares_`year'.dta", replace
    drop anio ubigeo dominio estrato
    save "`msumaria'", replace
restore
local lab300 education
local lab400 health
local lab500 labor
foreach mod in 300 400 500 {
    merge 1:1 `clave' using "`m`mod''", nolabel
    tab _merge
    assert _merge!=2
    rename _merge merge_`lab`mod''
}
merge m:1 `hogar' using "`msumaria'", nolabel
tab _merge
assert _merge!=2
rename _merge merge_summary

* El INEI dejó de incluir los dos indicadores en el módulo 500 desde 2024.
if `year'>=2024 {
    tempvar agro gobierno grande familia empresa unidad seguro
    gen byte `agro'=inrange(p506r4,111,990)
    gen byte `gobierno'=inlist(p506r4,8411,8412,8413,8421,8422,8423,8430)
    gen byte `grande'=(inrange(p512b,31,9999) | missing(p512b)) & !inlist(p507,2,6)
    gen byte `familia'=inlist(p507,5,7)
    gen byte `empresa'=(inlist(p510,1,2,3) | p510a1==1 | (!`agro' & `grande')) & !`familia'
    replace `empresa'=1 if `gobierno' | (p507==7 & p510==2)
    gen byte `unidad'=1 if `empresa'
    replace `unidad'=3 if p507==6
    replace `unidad'=2 if missing(`unidad') & `agro'
    replace `unidad'=1 if missing(`unidad') & inlist(p510a1,1,2)
    replace `unidad'=2 if missing(`unidad') & p510a1==3
    replace `unidad'=2 if `unidad'==1 & `familia' & p512b<6
    gen byte `seguro'=inlist(1,p419a1,p419a2,p419a3,p419a4,p419a5,p419a8)
    gen byte ocupinf=1 if ocu500==1 & (`familia' | `unidad'==2)
    replace ocupinf=2 if ocu500==1 & inlist(p507,1,2) & `unidad'==1
    replace ocupinf=1+`seguro' if ocu500==1 & inlist(p507,3,4,6) & `unidad'!=2
    gen byte emplpsec=1 if ocupinf==1 & `unidad'==2
    replace emplpsec=2 if ocupinf==1 & inlist(`unidad',1,3)
    drop `agro' `gobierno' `grande' `familia' `empresa' `unidad' `seguro'
}
isid `clave', sort
compress
save "output/stata/survey_`year'.dta", replace

keep if resident & inrange(p208a,14,120) & inrange(fac500a,1e-10,1e10)
assert inrange(mes,1,12) & inrange(estrato_500,1,8) & !missing(dominio)
gen int mes_ref=ym(anio,mes)-1
format mes_ref %tm
gen byte trimestre=ceil(mes/3)
gen double peso=fac500a
egen long he_estrato=group(dominio estrato_500)
egen long he_upm=group(he_estrato conglome)
gen byte sexo=p207_500
gen int edad=p208a
gen byte departamento=real(substr(ubigeo,1,2))
gen byte area=estrato_500>=6
assert inrange(departamento,1,25)

* Trabajo declarado, búsqueda activa y disponibilidad.
tempvar trabajo ninguno busca pasivo impago evaluar listo luego
gen byte `trabajo'=0
gen byte `ninguno'=1
foreach v in p501 p502 p503 p5041 p5042 p5043 p5044 p5045 p5046 p5047 p5048 p5049 p50410 p50411 {
    replace `trabajo'=1 if `v'==1
    replace `ninguno'=0 if `v'!=2
}
if `year'<2020 {
    gen byte `busca'=inrange(p550,1,6)
    gen byte `pasivo'=p550==7
}
else {
    gen byte `busca'=0
    forvalues j=1/6 {
        replace `busca'=1 if p550_`j'==`j'
    }
    gen byte `pasivo'=p550_7==7 & !`busca'
}
gen byte `impago'=inlist(p507,5,7)
gen byte `evaluar'=`ninguno' | (`trabajo' & `impago' & i513t<15)
gen byte `listo'=p547==1 & p548==1
gen byte `luego'=p545==2 & inrange(p546,3,8)
gen byte status=1 if `trabajo' & (inlist(p507,1,2,3,4,6) | (`impago' & inrange(i513t,15,168)))
replace status=2 if missing(status) & `evaluar' & ((p545==1 & `busca') | ///
    (p545==2 & inlist(p546,1,2)) | (`luego' & `listo' & (p549==10 | (p549==11 & `busca'))))
replace status=3 if missing(status) & `evaluar' & ((p545==1 & `pasivo') | ///
    (`luego' & (p547==2 | (p547==1 & p548==2) | ///
    (`listo' & (inrange(p549,1,9) | p549==12 | (p549==11 & `pasivo'))))))
drop `trabajo' `ninguno' `busca' `pasivo' `impago' `evaluar' `listo' `luego'
gen byte ocupado=status==1 if !missing(status)
gen byte activo=inlist(status,1,2) if !missing(status)
gen byte desocupado=status==2 if !missing(status)
gen byte formal=ocupinf==2 if status==1 & inlist(ocupinf,1,2)
gen byte informal=1-formal
gen byte acceso=cond(status==1,formal,0) if !missing(status)
gen byte dep=inlist(p507,3,4,5,6) | (p507==7 & (p5046==1 | p50410==1))
gen byte libre=p507==5 | (p507==7 & p50410==1 & p5046!=1)
gen byte familiar=libre
gen byte cuenta=p507==2
gen byte patron=p507==1
gen byte independiente=cuenta | patron
gen byte asalariado=dep & !libre
gen byte otro=!(dep | independiente)
gen byte estado=.
replace estado=1 if ocupado==1 & asalariado & formal==1
replace estado=2 if ocupado==1 & asalariado & formal==0
replace estado=3 if ocupado==1 & independiente
replace estado=4 if ocupado==1 & familiar
replace estado=5 if status==2
replace estado=6 if status==3
gen byte estado4=cond(dep & formal==1,1,cond(dep & formal==0,2,cond(independiente,3,.))) if ocupado==1
replace estado4=4 if status==3
gen int division=floor(p506r4/100) if status==1
gen int ocupacion=floor(p505r4/100) if status==1
gen byte nivel=p301a_500
gen byte tamano=p512a if inrange(p512a,1,5)
gen byte sectorinf=emplpsec==1 if inlist(emplpsec,1,2)
gen byte estudia=p307==1 if inlist(p307,1,2)
replace estudia=0 if p306==2
gen byte agro=inlist(division,1,2) if inrange(division,1,99)
gen byte edad_grupo=1+(edad>=18)+(edad>=25)+(edad>=35)+(edad>=45)+(edad>=55)+(edad>=65)
recode nivel (1/4=1) (5/6=2) (7/8=3) (9/11=4) (else=.), gen(educacion)
recode division (1/3=1) (5/9=2) (10/33=3) (35/39=4) (41/43=5) (45/47=6) (49/99=7) (else=.), gen(rama)

* Pago en efectivo mensual o ganancia neta, siempre en soles corrientes.
gen double ingreso=p524a1*cond(p523==1,260/12,cond(p523==2,52/12,cond(p523==3,2,1))) ///
    if asalariado & inrange(p523,1,4) & inrange(p524a1,0,99998)
replace ingreso=p530a if independiente & abs(p530a)<99999
replace ingreso=0 if libre
replace ingreso=. if status!=1
gen double horas_pri=i513t if inrange(i513t,0,168)
gen double horas=i513t+cond(p514==2,0,i518) if inlist(p514,1,2)
replace horas=. if !inrange(horas,0,168)
gen byte desea=p521==1 if inlist(p521,1,2)
gen byte disponible=p521a==1 if inlist(p521a,1,2)
gen byte afiliado=p558a5==0 if inlist(p558a5,0,5)
tempvar demora
gen int `demora'=(anio-p558b2)*12+mes-p558b1
gen byte cotiza=inrange(`demora',0,1) if inrange(p558b2,1900,anio) & inrange(p558b1,1,12) & `demora'>=0 & p558b3!=1
replace cotiza=0 if afiliado==0
drop `demora'
gen byte regular=inlist(p507,3,4) & inlist(p510,5,6) & inlist(p512a,4,5) & inlist(p511a,1,2,3,7)
gen byte snp=p558a2==2 & p558a1!=1
gen byte salud=inlist(1,p4191,p4192,p4193,p4194,p4195,p4196,p4197,p4198) ///
    if !missing(p4191,p4192,p4193,p4194,p4195,p4196,p4197,p4198)
gen byte pobre=inlist(pobreza,1,2) if inrange(pobreza,1,3)
isid `clave', sort
compress
save "output/stata/personas_`year'.dta", replace
