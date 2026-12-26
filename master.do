* Run from the root of ENAHO-Peru. Arguments are first, last, fetch/local, annual/all/panel.
version 17
clear all
set more off
set varabbrev off
args first last mode target
if "`first'"=="" local first 2007
if "`last'"=="" local last 2025
if "`mode'"=="" local mode fetch
if "`target'"=="" local target all
assert inrange(`first',2007,2025) & inrange(`last',`first',2025)
assert inlist("`mode'","fetch","local") & inlist("`target'","annual","all","panel","quarterly")
capture mkdir output
capture mkdir output/stata

* Los módulos del INEI suelen incluir subcarpetas. Nunca elegir entre dos revisiones.
program define enaho_path, rclass
    args folder name
    local found ""
    local n 0
    local files : dir "`folder'" files "*", respectcase
    foreach f of local files {
        if ustrlower("`f'")==ustrlower("`name'") {
            local ++n
            local found "`folder'/`f'"
        }
    }
    local subdirs : dir "`folder'" dirs "*", respectcase
    foreach sub of local subdirs {
        if "`sub'"=="__MACOSX" continue
        enaho_path "`folder'/`sub'" "`name'"
        local n=`n'+r(n)
        if r(n)>0 local found "`r(path)'"
    }
    return scalar n=`n'
    return local path "`found'"
end

program define enaho_find, rclass
    args folder name
    mata: st_local("exists",strofreal(direxists(st_local("folder"))))
if !`exists' {
        display as error "Falta la carpeta de originales `folder'"
        exit 601
    }
    if fileexists("`folder'/`name'") {
        return local path "`folder'/`name'"
        exit
    }
    enaho_path "`folder'" "`name'"
    if r(n)!=1 {
        display as error "Se esperaba una copia de `name' en `folder'. Se encontraron " r(n)
        exit 601
    }
    return local path "`r(path)'"
end

local raw data/raw
local panels data/raw/panel
if "`mode'"=="local" {
    local r : environment ENAHO_RAW
    local p : environment ENAHO_PANEL
    if "`r'"!="" local raw "`r'"
    if "`p'"!="" local panels "`p'"
}
if "`target'"=="quarterly" {
    assert `last'==2025
    if "`mode'"=="fetch" do code/download/fetch.do 2025 2025 spec/imr.csv
    do code/stata/quarterly.do "`raw'"
    exit
}
if "`target'"!="panel" {
    if "`mode'"=="fetch" do code/download/fetch.do `first' `last'
    forvalues year=`first'/`last' {
        display as text "ENAHO `year'"
        do code/stata/annual.do `year' "`raw'"
    }
}
if "`target'"!="annual" & `first'<`last' {
    local begin = cond(`first'<2011,2011,min(`first'+4,2023))
    if `first'>=2023 local begin 2025
    local end = cond(`last'<=2011,2011,min(`last'+3,2024))
    if `last'>=2024 local end 2025
    if "`mode'"=="fetch" do code/download/fetch.do `begin' `end' spec/panels.csv
    local stop=`last'-1
    forvalues year=`first'/`stop' {
        display as text "Panel ENAHO `year'"
        do code/stata/panel.do `year' "`panels'"
    }
}
display as result "ENAHO OK"
