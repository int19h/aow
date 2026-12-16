unit RIsoHex;

{ Draft declarations of RIsoHex, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, PlugInM, GFXE, ImageLib, DisplayC, Sound, NetworkE, aowFX, HSEngine, IsoHex, ILTer, Terrain, Hexagon, Road, BorderHx, IvDictio, IvAMulti, IvBinDic, IvMulti, RMapObj;

type
  TIsometricHexagonEditForm = class;
  TIsometricHexagonResourceEditor = class;


  { TIsometricHexagonEditForm (instance size 804, VMT 00407FB0) }
  TIsometricHexagonEditForm = class(TMapObjectResourceEditForm)
  public
    published procedure FormCreate(Sender: TObject); public
  end;

  { TIsometricHexagonResourceEditor (instance size 8, VMT 004080EC) }
  TIsometricHexagonResourceEditor = class(TEObjectEditor)
  public
    class function EditorClassID: Integer; override;
    class procedure Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent); override;
  end;


implementation

class function TIsometricHexagonResourceEditor.EditorClassID: Integer;
begin Result := $2016E; end;

class procedure TIsometricHexagonResourceEditor.Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent);
begin TIsometricHexagonEditForm.CreateForm(THSEngine(AEngine), TMapObjectResource(Obj), Done); end;
type TIsoHexCreateView=class(TIsometricHexagonEditForm) private v01,v02,v03,v04,v05,v06,v07,v08,v09,v10,v11,v12,v13,v14,v15,v16,v17,v18,v19,v20,v21,v22,v23,v24,v25,v26,v27,v28,v29,v30,v31,v32,v33,v34,v35,v36,v37,v38,v39,v40,v41,v42,v43,v44,v45,v46,v47,v48,v49,v50,v51,v52,v53,v54,v55,v56,v57,v58:Byte; public procedure vmt84; override; abstract; end; { K81: cast-only view, never instantiated; the override after 58 fields keeps Self in EBX in FormCreate }
procedure TIsometricHexagonEditForm.FormCreate(Sender: TObject);
begin
  inherited FormCreate(Sender);
  TIsoHexCreateView(Self).vmt84;
end;


end.
