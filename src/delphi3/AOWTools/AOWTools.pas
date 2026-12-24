unit AOWTools;

{ AOWTools, from AOWTools.dpl.
  Layouts and VMT order follow data/classes.json. }


interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, PlugInM, GFXE, ImageLib, DisplayC, Sound, NetworkE, aowFX, HSEngine, IsoHex, ILTer, Terrain, Hexagon, Road, BorderHx, IvDictio, IvAMulti, IvBinDic, IvMulti;




function GetPackageInfoTable: Integer; { AOWTools.@GetPackageInfoTable }
procedure PackageLoad; { AOWTools.@PackageLoad; signature guessed }
procedure PackageUnload; { AOWTools.@PackageUnload; signature guessed }

implementation

function GetPackageInfoTable: Integer;
begin Result := 0; end;

procedure PackageLoad;
begin end;

procedure PackageUnload;
begin end;



end.
