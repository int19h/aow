unit AoWREFrm;

{ AoW resource modal editor, instance size $1FC, inherited fields only. }

{$R+,Q+}

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, PlugInM, GFXE, ImageLib, DisplayC, Sound, NetworkE, aowFX, HSEngine, IsoHex, ILTer, Terrain, Hexagon, Road, BorderHx, IvDictio, IvAMulti, IvBinDic, IvMulti, ResEForm;

type
  TAoWResourceEditForm = class;


  { TAoWResourceEditForm (instance size 508, VMT 0040BC6C) }
  TAoWResourceEditForm = class(TResourceEditForm)
  public
    destructor Destroy; override;
    constructor vmt80(AEngine: TEngine; Resource: TEResource; Done: TEditDoneEvent); override;
  end;


implementation

uses MDIForm;
type TDisplayView=class(TCustomDisplay) private v01,v02,v03,v04,v05,v06,v07,v08,v09,v10,v11,v12,v13,v14,v15,v16,v17,v18,v19,v20,v21,v22,v23,v24,v25,v26,v27,v28,v29,v30,v31,v32,v33,v34,v35,v36,v37,v38,v39,v40,v41,v42,v43,v44,v45,v46,v47,v48,v49,v50,v51,v52,v53,v54,v55,v56,v57,v58:Byte; public procedure PauseFrameUpdateLoop; override; abstract; procedure ResumeFrameUpdateLoop; override; abstract; end;
constructor TAoWResourceEditForm.vmt80(AEngine: TEngine; Resource: TEResource; Done: TEditDoneEvent);
begin { Match trials (3): named temporaries, with scopes, Pointer casts, zero-shift scheduling; still differs. }
  inherited vmt80(AEngine, Resource, Done);
  with MainForm do
    if HSMEdit.Activated then TDisplayView(HSMEdit).PauseFrameUpdateLoop;
  ShowModal;
end;

destructor TAoWResourceEditForm.Destroy;
begin { Match trials (3): named temporaries, with scopes, Pointer casts, zero-shift scheduling; still differs. }
  with MainForm do
    if HSMEdit.Activated then TDisplayView(HSMEdit).ResumeFrameUpdateLoop;
  inherited Destroy;
end;


end.
