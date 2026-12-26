* Enlaces consecutivos con el factor longitudinal oficial de cada par de años.
version 17
args year root
local next=`year'+1
import delimited "spec/links.csv", clear varnames(1) stringcols(_all)
keep if year=="`year'"
assert _N==1
foreach v in link_release weight_release flag_link flag_weight weight {
    local `v'=`v'[1]
}
local key conglome vivienda hogar codperso
local origin conglome_o vivienda_o hogar_o codperso_o
local dest conglome_d vivienda_d hogar_d codperso_d
local fields anio mes mes_ref sexo edad estado status estado4 formal independiente cuenta patron ///
    familiar libre asalariado dep ingreso salud horas estudia peso he_estrato he_upm area ///
    division agro departamento
tempfile pairs
* El panel 2020-24 contiene enlaces sin factor. Exigir las ocho claves en ambas ediciones.
local sources weight
if `link_release'!=`weight_release' local sources weight link
foreach s of local sources {
    local end=``s'_release'
    local flag `flag_`s''
    local tag "`=`end'-4'-`end'"
    local folder "`root'/PANEL `tag'"
    mata: st_local("exists",strofreal(direxists(st_local("folder"))))
    if !`exists' local folder "`root'/`tag'"
    mata: st_local("exists",strofreal(direxists(st_local("folder"))))
    if !`exists' local folder "data/raw/panel/`tag'"
    local name enaho01a-`tag'-300-panel.dta
    if `end'>=2024 local name enaho01-`tag'-200-panel.dta
    enaho_find "`folder'" "`name'"
    local file "`r(path)'"
    local ids `key'
    if `end'==2011 local ids con viv hog codp
    local columns ""
    foreach y in `year' `next' {
        local yy=substr("`y'",3,2)
        foreach k of local ids {
            local columns `columns' `k'_`yy'
        }
    }
    local extras ""
    if "`flag'"!="none" local extras `flag'
    if "`s'"=="weight" local extras `extras' `weight'
    use `columns' `extras' using "`file'", clear
    if "`flag'"!="none" {
        keep if `flag'==1
        drop `flag'
    }
    if "`s'"=="weight" {
        rename `weight' peso
        keep if inrange(peso,1e-10,1e10)
    }
    rename (`columns') (`origin' `dest')
    foreach k in `origin' `dest' {
        capture confirm string variable `k'
        if !_rc destring `k', replace
        keep if `k'>0 & !missing(`k')
    }
    isid `origin' `dest'
    if "`s'"=="link" merge 1:1 `origin' `dest' using "`pairs'", keep(match) nogen
    save "`pairs'", replace
}
foreach suffix in o d {
    local a=cond("`suffix'"=="o",`year',`next')
    use `key' `fields' using "output/stata/personas_`a'.dta", clear
    destring `key', replace
    rename (*) (*_`suffix')
    local id `origin'
    if "`suffix'"=="d" local id `dest'
    merge 1:1 `id' using "`pairs'", keep(match) nogen
    save "`pairs'", replace
}
keep if sexo_o==sexo_d & !missing(sexo_o) & inrange(edad_d-edad_o,0,2)
rename (he_estrato_o he_upm_o) (he_estrato he_upm)
isid `dest'
isid `origin', sort
assert _N>0 & inrange(peso,1e-10,1e10)
order `origin' `dest' peso
compress
save "output/stata/panel_`year'_`next'.dta", replace
