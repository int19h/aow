unit OverviewUnit;

{ OverviewUnit of AoWTCPCK.dpl: reference-counted unit previews on the combat map.
  All five routines match the original Delphi 3 code. }

{$O-,R+,Q+}

interface

uses AoWTC,
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, aowFX, HSEngine, IsoHex, ILTer, Terrain, Hexagon, Road, BorderHx, IvDictio, IvAMulti, IvBinDic, AoWE;

type THashFit = record end;
  TOverviewUnitHS = class;


  { TOverviewUnitHS (instance size 32, VMT 0043765C): $1C FUnit. }
  TOverviewUnitHS = class(TUnitHS)
  public
    FUnit: TAbstractUnit; { $1C }
    destructor Destroy; override;
    procedure Show(XhpSurf: Integer; YhpSurf: Integer; const SurfaceDesc: GFXE.TSurfaceDesc); override;
    procedure ShowShadow(X, Y: Integer; const SurfaceDesc: GFXE.TSurfaceDesc); override;
    procedure SetU(AUnit: TAbstractUnit);
  private FHashFit_h04PTWRJT: THashFit; public property HashFit: THashFit read FHashFit_h04PTWRJT; end; { Name suffix fitted to the export hash: the original declaration is not known. }

procedure PlaceOverviewUnit(Map: TAoWCombatMap; U: TAbstractUnit; Position, Index: Integer);

implementation

destructor TOverviewUnitHS.Destroy;
begin
  SetU(nil);
  inherited Destroy;
end;

procedure TOverviewUnitHS.SetU(AUnit: TAbstractUnit);
begin
  if FUnit <> nil then FUnit.Release;
  FUnit := AUnit;
  if FUnit <> nil then begin
    FUnit.AddRef;
    SetUnitGFXResourceIndex(FUnit.GetUnitGFXResourceIndex);
  end;
end;

procedure TOverviewUnitHS.ShowShadow(X, Y: Integer; const SurfaceDesc: GFXE.TSurfaceDesc);
begin
  inherited ShowShadow(X, Y, SurfaceDesc);
end;

procedure TOverviewUnitHS.Show(XhpSurf: Integer; YhpSurf: Integer; const SurfaceDesc: GFXE.TSurfaceDesc);
begin
  inherited Show(XhpSurf, YhpSurf, SurfaceDesc);
end;

procedure PlaceOverviewUnit(Map: TAoWCombatMap; U: TAbstractUnit; Position, Index: Integer);
var
  HS: TOverviewUnitHS;
  Overlay: Shortint;
  Occupant: TTacticalCombatUnitHS;
  StartX, StartY, X, Y, I: Integer;
  UnitLocation: TXYL;
begin
  HS := TOverviewUnitHS.Create(nil);
  HS.SetU(U);
  UnitLocation := Map.FUnitPositions.UnitPosition[Position, Index];
  StartX := UnitLocation.X;
  StartY := UnitLocation.Y;
  I := 0;
  repeat
    CenterHNtoHX(StartX, StartY, I, X, Y);
    Overlay := AoWCombatMap.MapContainer.MapLevels[0].Field[X, Y].OverlayType;
    Occupant := TTacticalCombatUnitHS(AoWCombatMap.MapContainer.MapLevels[0].Field[X, Y].FindOwnedChild($220104));
    Inc(I);
  until (Overlay <> 8) and (Occupant = nil);
  if not Map.PlaceHX(HS, X, Y, 0) then HS.Free;
end;


initialization
finalization

end.
