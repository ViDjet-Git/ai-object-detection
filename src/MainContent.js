import './MainContent.css'
import Button from 'react-bootstrap/Button';
import React, { useState } from 'react';
import ReactPlayer from 'react-player';

function MainContent() {
  const [file, setFile] = useState(0);
  const [download, setDownload] = useState('');
  const [error, setError] = useState('')
  const [fileLink, setFileLink] = useState('');
  const [fileFormat, setFileFormat] = useState('');
  const [downloadIsVid, setDownloadIsVid] = useState(false);

  function Refresh(e) {
    console.log("START REFRESH");
    e.preventDefault();
    setFile(0);
    setError('');
    setDownload('');
    setFileLink('');
    setFileFormat('');
    setDownloadIsVid(false);
  }

  function handleChangeFile(e) {
    console.log("START INPUT");
    e.preventDefault();
    const files = e.target.files;
    console.log(files[0]);
    if(files[0] === undefined) return;
    const fileSize = parseFloat(((files[0].size/1024)/1024).toFixed(4));
    console.log(fileSize);
    console.log(files[0].type);
    if(files && files[0]){
      if(fileSize < 10){
        setFile(files[0]);
        setFileLink(URL.createObjectURL(files[0]));
        setFileFormat(files[0].type);
      } else{
        setError("File too big (More than 10 MB)")
      }
    } else {
      setError("Incorect file input")
    }
  };

  function handleSubmit(e) {
    e.preventDefault();
    if(file !== 0) {
      setError('');
      const data = new FormData();
      data.append('file', file);
      console.log(file);
      fetch('http://localhost:5000/api/upload',{
        method: 'POST',
        headers: {
          'Access-Control-Allow-Origin': '*'
        },
        body: data,
      }).then(async (resp) => {
        const json = await resp.json()
        console.log(json)
        if(json.status === 1 && json.image){
          setDownload('http://localhost:5000' + json.image)
        } else if(json.status === 1 && json.video){
          setDownload('http://localhost:5000' + json.video)
          setDownloadIsVid(true)
        } else {
          setError(json.error)
        }
      })
    } else {
      setError("Choose your image");
    }
  };

  return (
    <div className="MainContent text-center mt-3">
      <h2 className='fs-3'>Unleash the power of cutting-edge artificial intelligence 
      with <b>ObjectProbe AI</b>, your go-to web application for seamlessly 
      detecting objects in photos/videos</h2>
      <div className={error === '' ? 
      'd-none'
      :
      'mt-3 text-danger'
      }>
      {error}
      </div>
      {download === '' ?
        <form onSubmit={handleSubmit}>
        <label htmlFor='getFile' className={file === 0 ? 'Load mt-3 d-block' : 'mt-2 d-block'}>
        {file === 0 ?
        <div>
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" fill="currentColor" className="bi bi-upload m-1" viewBox="0 0 16 16" stroke='black' strokeWidth='0.2'>
          <path d="M.5 9.9a.5.5 0 0 1 .5.5v2.5a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-2.5a.5.5 0 0 1 1 0v2.5a2 2 0 0 1-2 2H2a2 2 0 0 1-2-2v-2.5a.5.5 0 0 1 .5-.5"/>
          <path d="M7.646 1.146a.5.5 0 0 1 .708 0l3 3a.5.5 0 0 1-.708.708L8.5 2.707V11.5a.5.5 0 0 1-1 0V2.707L5.354 4.854a.5.5 0 1 1-.708-.708z"/>
        </svg>
        <div>Load image/video here<br/>
        (jpeg, jpg, png, bmp, mp4)</div>
        </div>
        :
        <div className='h6 text-secondary mt-3'>
          <img className={fileFormat === 'video/mp4' ? 'd-none' : 'd-inline mb-2'} src={fileLink} alt='preview' width='40%' height='40%'/>
          <div className={fileFormat === 'video/mp4' ? 'mb-2 d-flex justify-content-center' : 'd-none'}>
          <ReactPlayer url={fileLink} controls={true} muted/>
          </div>
          <br/>-To change the file, click HERE-
        </div>
        }
      </label>
      <input type='file' name='file' id='getFile' className='d-none' multiple={false} 
      onChange={handleChangeFile}
      accept='.jpg,.png,.jpeg,.bmp,.mp4'/>
      <Button type='submit' variant='success' className='mt-3'>DETECT</Button>
      </form>
      :
      <div>
        {downloadIsVid ?
        <div className='mt-3 text-success h5'>
        Click on the button to download created Video<br/>
        <p className='text-secondary h6'>(If there are no labels on the video, then no object was detected)</p>
        <div className='mb-2 d-flex justify-content-center'>
          <ReactPlayer url={download} controls={true} muted/>
        </div>
        <br/>
        <Button className='mt-3' onClick={Refresh}>
          Load another file
        </Button>
        <Button className='mt-3 ms-3 bg-success' href={download}>
          Download
        </Button>
        </div>
        :
        <div className='mt-3 text-success h5'>
        Click on the photo to download<br/>
        <p className='text-secondary h6'>(If there are no labels on the foto, then no object was detected)</p>
        <a href={download} download>
        <img className='d-inline m-1' src={download} alt='download' width='40%' height='40%'/>
        </a>
        <br/>
        <Button className='mt-3' onClick={Refresh}>
          Load another file
        </Button>
        </div>
        }
      </div>
      }
    </div>
  );
}

export default MainContent;