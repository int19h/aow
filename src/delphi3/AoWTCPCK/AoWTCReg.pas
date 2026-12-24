unit AoWTCReg;

{ AoWTCReg, AoWTCPCK.dpl: register the tactical-combat classes in original order. }

{$O-,Q+,R+}

interface
uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine,
  GFXE, ImageLib, Sound, NetworkE, aowFX, HSEngine, IsoHex, ILTer, Terrain, Hexagon, Road, BorderHx, IvDictio, IvAMulti, IvBinDic, AoWE;



procedure RegisterTacticalCombat(AEngine: TAoWEngine);

implementation
uses
  WorkShop, IsoCombatHex, Townhall, House, SingleCombatHex, MainStructure,
  CombatStructure, CenterViewLoc, FleeLoc, CombatHex, CombatTE, CombatTerrain,
  CombatRoad, CombatObstacle, CombatILTer, CityWall, CombatFire, AoWTC;

procedure RegisterTacticalCombat(AEngine: TAoWEngine);
begin
  RegisterAoWTCClasses(AEngine);
  RegisterCombatILTerrain(AEngine);
  RegisterCombatHexagon(AEngine);
  RegisterCombatRoad(AEngine);
  RegisterCombatTerrain(AEngine);
  RegisterCityWall(AEngine);
  RegisterWorkshop(AEngine);
  RegisterTownhall(AEngine);
  RegisterHouse(AEngine);
  RegisterFleeLocation(AEngine);
  RegisterSingleCombatHexagon(AEngine);
  RegisterCombatObstacle(AEngine);
  RegisterCombatTE(AEngine);
  RegisterIsometricCombatHexagon(AEngine);
  RegisterMainStructure(AEngine);
  RegisterCenterViewLocation(AEngine);
  RegisterCombatFire(AEngine);
end;


initialization
finalization

end.
